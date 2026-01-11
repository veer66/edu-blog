from starlette.responses import JSONResponse
from typing import TypedDict
import aiosqlite
import json
from jsonschema import validate, ValidationError
from typing import get_type_hints
from shared.decorators.endpoint_decorator import endpoint
from posts.dto import PostCreate, PostUpdate, Post, PostListResponse, PostResponse, DeleteResponse, ErrorResponse
from posts.repository import PostsRepository


# Initialize repository
posts_repo = PostsRepository()


# API Endpoints for posts
@endpoint("GET", "/api/posts/")
async def list_posts() -> list[Post]:
    """
    Retrieve a list of all blog posts
    """
    return await posts_repo.get_all_posts()


@endpoint("GET", "/api/posts/{post_id:int}")
async def get_post(post_id: int) -> Post:
    """
    Retrieve a single blog post by ID
    """
    post = await posts_repo.get_post_by_id(post_id)
    if post is None:
        raise ValueError("Post not found")
    return post


@endpoint("POST", "/api/posts/")
async def create_post(post_data: PostCreate) -> Post:
    """
    Create a new blog post
    """
    return await posts_repo.create_post(post_data)


@endpoint("PUT", "/api/posts/{post_id:int}")
async def update_post(post_id: int, post_data: PostUpdate) -> Post:
    """
    Update an existing blog post by ID
    """
    # Check if post exists first
    existing_post = await posts_repo.get_post_by_id(post_id)
    if existing_post is None:
        raise ValueError("Post not found")

    return await posts_repo.update_post(post_id, post_data)


@endpoint("DELETE", "/api/posts/{post_id:int}")
async def delete_post(post_id: int) -> DeleteResponse:
    """
    Delete a blog post by ID
    """
    # Check if post exists first
    existing_post = await posts_repo.get_post_by_id(post_id)
    if existing_post is None:
        raise ValueError("Post not found")

    await posts_repo.delete_post(post_id)
    return {'message': 'Post deleted successfully'}