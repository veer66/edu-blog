from starlette.responses import JSONResponse
from typing import List, Optional, TypedDict
import aiosqlite
import json
from jsonschema import validate, ValidationError
from typing import get_type_hints
from shared.decorators.endpoint_decorator import endpoint


# TypedDict definitions for comments
class CommentCreate(TypedDict):
    post_id: int
    content: str
    author: Optional[str]


class CommentUpdate(TypedDict):
    content: str
    author: Optional[str]


class Comment(TypedDict):
    id: int
    post_id: int
    content: str
    author: str
    created_at: str
    updated_at: str


class CommentListResponse(TypedDict):
    comments: List[Comment]


class CommentResponse(TypedDict):
    comment: Comment


class DeleteResponse(TypedDict):
    message: str


class ErrorResponse(TypedDict):
    error: str


# Helper function to get a comment by ID
async def get_comment_by_id(comment_id: int) -> Optional[Comment]:
    """
    Helper function to retrieve a single comment by ID
    """
    async with aiosqlite.connect('blog.db') as db:
        async with db.execute('SELECT * FROM comments WHERE id = ?', (comment_id,)) as cursor:
            row = await cursor.fetchone()

        if row is None:
            return None

        comment = {
            'id': row[0],
            'post_id': row[1],
            'content': row[2],
            'author': row[3],
            'created_at': row[4],
            'updated_at': row[5]
        }

        return comment


# API Endpoints for comments
@endpoint("GET", "/api/posts/{post_id:int}/comments")
async def list_comments(post_id: int) -> List[Comment]:
    """
    Retrieve a list of all comments for a specific blog post
    """
    async with aiosqlite.connect('blog.db') as db:
        async with db.execute('SELECT * FROM comments WHERE post_id = ? ORDER BY created_at ASC', (post_id,)) as cursor:
            rows = await cursor.fetchall()

        comments = []
        for row in rows:
            comments.append({
                'id': row[0],
                'post_id': row[1],
                'content': row[2],
                'author': row[3],
                'created_at': row[4],
                'updated_at': row[5]
            })

        return comments


@endpoint("GET", "/api/comments/{comment_id:int}")
async def get_comment(comment_id: int) -> Comment:
    """
    Retrieve a single comment by ID
    """
    comment = await get_comment_by_id(comment_id)
    if comment is None:
        raise ValueError("Comment not found")
    return comment


@endpoint("POST", "/api/posts/{post_id:int}/comments")
async def create_comment(post_id: int, comment_data: CommentCreate) -> Comment:
    """
    Create a new comment for a specific blog post
    """
    # Verify that the post exists
    from posts.endpoints import get_post_by_id
    post = await get_post_by_id(post_id)
    if post is None:
        raise ValueError("Post not found")

    content = comment_data.get('content')
    author = comment_data.get('author', 'Anonymous')

    async with aiosqlite.connect('blog.db') as db:
        await db.execute(
            'INSERT INTO comments (post_id, content, author) VALUES (?, ?, ?)',
            (post_id, content, author)
        )
        await db.commit()

        # Get the ID of the newly inserted comment
        async with db.execute('SELECT last_insert_rowid()') as cursor:
            comment_id = (await cursor.fetchone())[0]

        # Return the created comment
        async with db.execute('SELECT * FROM comments WHERE id = ?', (comment_id,)) as cursor:
            row = await cursor.fetchone()

        created_comment = {
            'id': row[0],
            'post_id': row[1],
            'content': row[2],
            'author': row[3],
            'created_at': row[4],
            'updated_at': row[5]
        }

        return created_comment


@endpoint("PUT", "/api/comments/{comment_id:int}")
async def update_comment(comment_id: int, comment_data: CommentUpdate) -> Comment:
    """
    Update an existing comment by ID
    """
    # Check if comment exists first
    existing_comment = await get_comment_by_id(comment_id)
    if existing_comment is None:
        raise ValueError("Comment not found")

    content = comment_data.get('content')
    author = comment_data.get('author')

    async with aiosqlite.connect('blog.db') as db:
        await db.execute(
            '''UPDATE comments SET content = ?, author = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ?''',
            (content, author, comment_id)
        )
        await db.commit()

        # Return the updated comment
        updated_comment = await get_comment_by_id(comment_id)
        return updated_comment


@endpoint("DELETE", "/api/comments/{comment_id:int}")
async def delete_comment(comment_id: int) -> DeleteResponse:
    """
    Delete a comment by ID
    """
    # Check if comment exists first
    existing_comment = await get_comment_by_id(comment_id)
    if existing_comment is None:
        raise ValueError("Comment not found")

    async with aiosqlite.connect('blog.db') as db:
        await db.execute('DELETE FROM comments WHERE id = ?', (comment_id,))
        await db.commit()

    return {'message': 'Comment deleted successfully'}