from starlette.responses import JSONResponse
from typing import TypedDict
import aiosqlite
import json
from jsonschema import validate, ValidationError
from typing import get_type_hints
from shared.decorators.endpoint_decorator import endpoint
from users.dto import UserCreate, UserUpdate, User, Token, LoginRequest, RefreshTokenRequest, LogoutRequest, DeleteResponse, ErrorResponse
from users.repository import get_all_users, get_user_by_id, get_user_by_username, create_user, update_user, delete_user
from shared.auth import authenticate_user, create_access_token, create_refresh_token, verify_token
from datetime import timedelta
from shared.context import db_path_var

# Set the default database path in the context variable
db_path_var.set("blog.db")


@endpoint("GET", "/api/users/")
async def list_users() -> list[User]:
    """
    Retrieve a list of all users
    """
    return await get_all_users()


@endpoint("GET", "/api/users/{user_id:int}")
async def get_user(user_id: int) -> User:
    """
    Retrieve a single user by ID
    """
    user = await get_user_by_id(user_id)
    if user is None:
        raise ValueError("User not found")
    return user


@endpoint("POST", "/api/users/")
async def create_user_endpoint(user_data: UserCreate) -> User:
    """
    Create a new user
    """
    # Check if user already exists
    existing_user = await get_user_by_username(user_data['username'])
    if existing_user:
        raise ValueError("Username already taken")
    
    return await create_user(user_data)


@endpoint("PUT", "/api/users/{user_id:int}")
async def update_user_endpoint(user_id: int, user_data: UserUpdate) -> User:
    """
    Update an existing user by ID
    """
    # Check if user exists first
    existing_user = await get_user_by_id(user_id)
    if existing_user is None:
        raise ValueError("User not found")

    return await update_user(user_id, user_data)


@endpoint("DELETE", "/api/users/{user_id:int}")
async def delete_user_endpoint(user_id: int) -> DeleteResponse:
    """
    Delete a user by ID
    """
    # Check if user exists first
    existing_user = await get_user_by_id(user_id)
    if existing_user is None:
        raise ValueError("User not found")

    await delete_user(user_id)
    return {'message': 'User deleted successfully'}


@endpoint("POST", "/api/auth/login")
async def login(login_request: LoginRequest) -> Token:
    """
    Authenticate user and return access and refresh tokens
    """
    username = login_request['username']
    password = login_request['password']

    user = await authenticate_user(username, password)
    if not user:
        raise ValueError("Incorrect username or password")

    # Create access token
    access_token_expires = timedelta(minutes=30)
    access_token = await create_access_token(
        data={"sub": username, "user_id": user["id"]},
        expires_delta=access_token_expires
    )

    # Create refresh token
    refresh_token = await create_refresh_token(
        data={"sub": username, "user_id": user["id"]}
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


@endpoint("POST", "/api/auth/refresh")
async def refresh_token(refresh_request: RefreshTokenRequest) -> Token:
    """
    Refresh access token using refresh token
    """
    refresh_token_str = refresh_request['refresh_token']
    
    payload = await verify_token(refresh_token_str)
    if payload is None:
        raise ValueError("Invalid or expired refresh token")
    
    # Check if this is indeed a refresh token (has type refresh)
    token_type = payload.get("type")
    if token_type != "refresh":
        raise ValueError("Invalid token type")
    
    username = payload.get("sub")
    user_id = payload.get("user_id")
    
    if not username or not user_id:
        raise ValueError("Invalid token payload")
    
    # Verify user still exists
    user = await get_user_by_id(user_id)
    if not user:
        raise ValueError("User no longer exists")
    
    # Create new access token
    access_token_expires = timedelta(minutes=30)
    access_token = await create_access_token(
        data={"sub": username, "user_id": user_id}, 
        expires_delta=access_token_expires
    )
    
    # Create new refresh token
    new_refresh_token = await create_refresh_token(
        data={"sub": username, "user_id": user_id}
    )
    
    return {
        "access_token": access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer"
    }


@endpoint("POST", "/api/auth/logout")
async def logout(logout_request: LogoutRequest) -> DeleteResponse:
    """
    Logout user (invalidate refresh token)
    """
    # In a real implementation, you would add the refresh token to a blacklist
    # For now, we just return a success message
    return {'message': 'Successfully logged out'}