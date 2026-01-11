from starlette.responses import JSONResponse
from typing import TypedDict
import aiosqlite
import json
from jsonschema import validate, ValidationError
from typing import get_type_hints
from shared.decorators.endpoint_decorator import endpoint
from comments.dto import CommentCreate, CommentUpdate, Comment, CommentListResponse, CommentResponse, DeleteResponse, ErrorResponse
from comments.repository import CommentsRepository
from posts.repository import PostsRepository


# Initialize repositories
comments_repo = CommentsRepository()
posts_repo = PostsRepository()


# API Endpoints for comments
@endpoint("GET", "/api/posts/{post_id:int}/comments")
async def list_comments(post_id: int) -> list[Comment]:
    """
    Retrieve a list of all comments for a specific blog post
    """
    # Verify that the post exists
    post = await posts_repo.get_post_by_id(post_id)
    if post is None:
        raise ValueError("Post not found")

    return await comments_repo.get_comments_by_post_id(post_id)


@endpoint("GET", "/api/comments/{comment_id:int}")
async def get_comment(comment_id: int) -> Comment:
    """
    Retrieve a single comment by ID
    """
    comment = await comments_repo.get_comment_by_id(comment_id)
    if comment is None:
        raise ValueError("Comment not found")
    return comment


@endpoint("POST", "/api/posts/{post_id:int}/comments")
async def create_comment(post_id: int, comment_data: CommentCreate) -> Comment:
    """
    Create a new comment for a specific blog post
    """
    # Verify that the post exists
    post = await posts_repo.get_post_by_id(post_id)
    if post is None:
        raise ValueError("Post not found")

    # Add post_id to comment_data
    comment_data_with_post_id = {
        'post_id': post_id,
        'content': comment_data['content'],
        'author': comment_data.get('author', 'Anonymous')
    }

    return await comments_repo.create_comment(comment_data_with_post_id)


@endpoint("PUT", "/api/comments/{comment_id:int}")
async def update_comment(comment_id: int, comment_data: CommentUpdate) -> Comment:
    """
    Update an existing comment by ID
    """
    # Check if comment exists first
    existing_comment = await comments_repo.get_comment_by_id(comment_id)
    if existing_comment is None:
        raise ValueError("Comment not found")

    return await comments_repo.update_comment(comment_id, comment_data)


@endpoint("DELETE", "/api/comments/{comment_id:int}")
async def delete_comment(comment_id: int) -> DeleteResponse:
    """
    Delete a comment by ID
    """
    # Check if comment exists first
    existing_comment = await comments_repo.get_comment_by_id(comment_id)
    if existing_comment is None:
        raise ValueError("Comment not found")

    await comments_repo.delete_comment(comment_id)
    return {'message': 'Comment deleted successfully'}