from starlette.responses import JSONResponse
from typing import List, Optional, TypedDict
import aiosqlite
import json
from jsonschema import validate, ValidationError
from typing import get_type_hints
from shared.decorators.endpoint_decorator import endpoint


# TypedDict definitions for posts
class PostCreate(TypedDict):
    title: str
    content: str
    author: Optional[str]


class PostUpdate(TypedDict):
    title: str
    content: str
    author: Optional[str]


class Post(TypedDict):
    id: int
    title: str
    content: str
    author: str
    created_at: str
    updated_at: str


class PostListResponse(TypedDict):
    posts: List[Post]


class PostResponse(TypedDict):
    post: Post


class DeleteResponse(TypedDict):
    message: str


class ErrorResponse(TypedDict):
    error: str


# Helper function to get a post by ID
async def get_post_by_id(post_id: int) -> Optional[Post]:
    """
    Helper function to retrieve a single blog post by ID
    """
    async with aiosqlite.connect('blog.db') as db:
        async with db.execute('SELECT * FROM posts WHERE id = ?', (post_id,)) as cursor:
            row = await cursor.fetchone()

        if row is None:
            return None

        post = {
            'id': row[0],
            'title': row[1],
            'content': row[2],
            'author': row[3],
            'created_at': row[4],
            'updated_at': row[5]
        }

        return post


# API Endpoints for posts
@endpoint("GET", "/api/posts/")
async def list_posts() -> List[Post]:
    """
    Retrieve a list of all blog posts
    """
    async with aiosqlite.connect('blog.db') as db:
        async with db.execute('SELECT * FROM posts ORDER BY created_at DESC') as cursor:
            rows = await cursor.fetchall()

        posts = []
        for row in rows:
            posts.append({
                'id': row[0],
                'title': row[1],
                'content': row[2],
                'author': row[3],
                'created_at': row[4],
                'updated_at': row[5]
            })

        return posts


@endpoint("GET", "/api/posts/{post_id:int}")
async def get_post(post_id: int) -> Post:
    """
    Retrieve a single blog post by ID
    """
    post = await get_post_by_id(post_id)
    if post is None:
        raise ValueError("Post not found")
    return post


@endpoint("POST", "/api/posts/")
async def create_post(post_data: PostCreate) -> Post:
    """
    Create a new blog post
    """
    title = post_data.get('title')
    content = post_data.get('content')
    author = post_data.get('author', 'Anonymous')

    async with aiosqlite.connect('blog.db') as db:
        await db.execute(
            'INSERT INTO posts (title, content, author) VALUES (?, ?, ?)',
            (title, content, author)
        )
        await db.commit()

        # Get the ID of the newly inserted post
        async with db.execute('SELECT last_insert_rowid()') as cursor:
            post_id = (await cursor.fetchone())[0]

        # Return the created post
        async with db.execute('SELECT * FROM posts WHERE id = ?', (post_id,)) as cursor:
            row = await cursor.fetchone()

        created_post = {
            'id': row[0],
            'title': row[1],
            'content': row[2],
            'author': row[3],
            'created_at': row[4],
            'updated_at': row[5]
        }

        return created_post


@endpoint("PUT", "/api/posts/{post_id:int}")
async def update_post(post_id: int, post_data: PostUpdate) -> Post:
    """
    Update an existing blog post by ID
    """
    # Check if post exists first
    existing_post = await get_post_by_id(post_id)
    if existing_post is None:
        raise ValueError("Post not found")

    title = post_data.get('title')
    content = post_data.get('content')
    author = post_data.get('author')

    async with aiosqlite.connect('blog.db') as db:
        await db.execute(
            '''UPDATE posts SET title = ?, content = ?, author = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ?''',
            (title, content, author, post_id)
        )
        await db.commit()

        # Return the updated post
        updated_post = await get_post_by_id(post_id)
        return updated_post


@endpoint("DELETE", "/api/posts/{post_id:int}")
async def delete_post(post_id: int) -> DeleteResponse:
    """
    Delete a blog post by ID
    """
    # Check if post exists first
    existing_post = await get_post_by_id(post_id)
    if existing_post is None:
        raise ValueError("Post not found")

    async with aiosqlite.connect('blog.db') as db:
        await db.execute('DELETE FROM posts WHERE id = ?', (post_id,))
        await db.commit()

    return {'message': 'Post deleted successfully'}