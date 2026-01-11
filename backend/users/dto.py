from typing import TypedDict, Annotated

class UserCreate(TypedDict):
    username: Annotated[str, {"min_length": 1}]
    email: Annotated[str, {"min_length": 1}]
    password: Annotated[str, {"min_length": 1}]


class UserUpdate(TypedDict):
    username: Annotated[str, {"min_length": 1}]
    email: Annotated[str, {"min_length": 1}]


class User(TypedDict):
    id: int
    username: str
    email: str


class Token(TypedDict):
    access_token: str
    refresh_token: str
    token_type: str


class TokenData(TypedDict):
    username: str | None


class LoginRequest(TypedDict):
    username: str
    password: str


class RefreshTokenRequest(TypedDict):
    refresh_token: str


class LogoutRequest(TypedDict):
    refresh_token: str


class DeleteResponse(TypedDict):
    message: Annotated[str, {"min_length": 1}]


class ErrorResponse(TypedDict):
    error: Annotated[str, {"min_length": 1}]