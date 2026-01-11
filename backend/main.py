from starlette.applications import Starlette
from starlette.responses import JSONResponse, HTMLResponse
from starlette.routing import Route, Mount
from starlette.staticfiles import StaticFiles
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.schemas import SchemaGenerator
import aiosqlite
import datetime
from typing import Dict, get_type_hints, get_origin, get_args, TypedDict
import os
import json
from jsonschema import validate
import inspect
import functools


# Import endpoints from modules
from posts.endpoints import (
    list_posts, get_post, create_post, update_post, delete_post
)
from comments.endpoints import (
    list_comments, get_comment, create_comment, update_comment, delete_comment
)
from schema import schema_generator

# Import the endpoint decorator from the shared decorators module
from shared.decorators.endpoint_decorator import endpoint


# TypedDict definitions for API endpoints
class PostCreate(TypedDict):
    title: str
    content: str
    author: str | None


class PostUpdate(TypedDict):
    title: str
    content: str
    author: str | None


class Post(TypedDict):
    id: int
    title: str
    content: str
    author: str
    created_at: str
    updated_at: str


class PostListResponse(TypedDict):
    posts: list[Post]


class PostResponse(TypedDict):
    post: Post


class DeleteResponse(TypedDict):
    message: str


class ErrorResponse(TypedDict):
    error: str


# JSON Schemas (for validation)
POST_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "minLength": 1, "maxLength": 255},
        "content": {"type": "string", "minLength": 1},
        "author": {"type": "string", "minLength": 1, "maxLength": 255}
    },
    "required": ["title", "content"],
    "additionalProperties": False
}

POST_UPDATE_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "minLength": 1, "maxLength": 255},
        "content": {"type": "string", "minLength": 1},
        "author": {"type": "string", "minLength": 1, "maxLength": 255}
    },
    "required": ["title", "content"],
    "additionalProperties": False
}

# Define schema components
def typed_dict_to_json_schema(typed_dict_type):
    """Convert a TypedDict to a JSON schema"""
    if not hasattr(typed_dict_type, '__annotations__'):
        return {}

    properties = {}
    required = []

    for field_name, field_type in typed_dict_type.__annotations__.items():
        # Handle basic types
        if field_type == str:
            field_schema = {"type": "string"}
            # Add specific constraints for certain field names
            if field_name == "title":
                field_schema.update({"minLength": 1, "maxLength": 255})
            elif field_name == "content":
                field_schema.update({"minLength": 1})
            elif field_name == "author":
                field_schema.update({"minLength": 1, "maxLength": 255})
        elif field_type == int:
            field_schema = {"type": "integer"}
        elif field_type == float:
            field_schema = {"type": "number"}
        elif field_type == bool:
            field_schema = {"type": "boolean"}
        elif hasattr(field_type, '__origin__') and field_type.__origin__ is list:
            # Handle List[T] - for simplicity, assuming List[Post] for now
            field_schema = {"type": "array", "items": {}}
        elif hasattr(field_type, '__args__') and len(field_type.__args__) > 0:
            # Handle Optional[T] and similar
            inner_type = field_type.__args__[0]
            if inner_type == str:
                field_schema = {"type": "string"}
                # Add specific constraints for certain field names
                if field_name == "title":
                    field_schema.update({"minLength": 1, "maxLength": 255})
                elif field_name == "content":
                    field_schema.update({"minLength": 1})
                elif field_name == "author":
                    field_schema.update({"minLength": 1, "maxLength": 255})
            elif inner_type == int:
                field_schema = {"type": "integer"}
            else:
                field_schema = {"type": "object", "properties": {}}
        else:
            # For complex types like Post, use object with properties
            if field_type == Post:
                field_schema = {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Unique identifier for the post"},
                        "title": {"type": "string", "description": "Title of the post", "minLength": 1, "maxLength": 255},
                        "content": {"type": "string", "description": "Content of the post", "minLength": 1},
                        "author": {"type": "string", "description": "Author of the post", "minLength": 1, "maxLength": 255},
                        "created_at": {"type": "string", "format": "date-time", "description": "Creation timestamp"},
                        "updated_at": {"type": "string", "format": "date-time", "description": "Last update timestamp"}
                    },
                    "required": ["id", "title", "content", "author", "created_at", "updated_at"]
                }
            else:
                field_schema = {"type": "object", "properties": {}}

        properties[field_name] = field_schema
        required.append(field_name)

    # Add additionalProperties constraint for PostCreate and PostUpdate
    result = {
        "type": "object",
        "properties": properties,
        "required": required
    }

    # Add additionalProperties: false for PostCreate and PostUpdate to match original schemas
    if typed_dict_type in [PostCreate, PostUpdate]:
        result["additionalProperties"] = False

    return result

COMPONENTS = {
    "schemas": {
        "PostCreate": typed_dict_to_json_schema(PostCreate),
        "PostUpdate": typed_dict_to_json_schema(PostUpdate),
        "Post": typed_dict_to_json_schema(Post),
        "PostListResponse": typed_dict_to_json_schema(PostListResponse),
        "PostResponse": typed_dict_to_json_schema(PostResponse),
        "DeleteResponse": typed_dict_to_json_schema(DeleteResponse),
        "ErrorResponse": typed_dict_to_json_schema(ErrorResponse),
        "Error": {
            "type": "object",
            "properties": {
                "error": {"type": "string", "description": "Error message"}
            },
            "required": ["error"]
        }
    }
}

# Configure SchemaGenerator
schema_generator = SchemaGenerator({
    "openapi": "3.0.0",
    "info": {
        "title": "edu-blog API",
        "description": "API for the edu-blog platform",
        "version": "1.0.0"
    },
    "components": COMPONENTS
})


@endpoint("GET", "/api/posts/")
async def list_posts() -> list[Post]:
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


async def get_post_by_id(post_id: int) -> Post | None:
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


@endpoint("GET", "/api/posts/{post_id:int}")
async def get_post(post_id: int) -> Post:
    """
    Retrieve a single blog post by ID
    """
    try:
        post = await get_post_by_id(post_id)
        if post is None:
            raise ValueError("Post not found")
        return post
    except aiosqlite.Error as e:
        raise Exception(f"Database error retrieving post: {str(e)}")
    except Exception as e:
        raise Exception(f"Error retrieving post: {str(e)}")


@endpoint("POST", "/api/posts/")
async def create_post(post_data: PostCreate) -> Post:
    """
    Create a new blog post
    """
    try:
        title = post_data.get('title')
        content = post_data.get('content')
        author = post_data.get('author', 'Anonymous')

        # Validate required fields
        if title is None or not isinstance(title, str) or not title.strip():
            raise ValueError("Title cannot be empty")
        if content is None or not isinstance(content, str) or not content.strip():
            raise ValueError("Content cannot be empty")
        if author is None or not isinstance(author, str):
            author = 'Anonymous'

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

            if row is None:
                raise Exception("Created post could not be retrieved")

            created_post = {
                'id': row[0],
                'title': row[1],
                'content': row[2],
                'author': row[3],
                'created_at': row[4],
                'updated_at': row[5]
            }

            return created_post
    except aiosqlite.Error as e:
        raise Exception(f"Database error creating post: {str(e)}")
    except Exception as e:
        raise Exception(f"Error creating post: {str(e)}")


@endpoint("PUT", "/api/posts/{post_id:int}")
async def update_post(post_id: int, post_data: PostUpdate) -> Post:
    """
    Update an existing blog post by ID
    """
    try:
        # Check if post exists first
        existing_post = await get_post_by_id(post_id)
        if existing_post is None:
            raise ValueError("Post not found")

        title = post_data.get('title')
        content = post_data.get('content')
        author = post_data.get('author')

        # Validate required fields
        if title is None or not isinstance(title, str) or not title.strip():
            raise ValueError("Title cannot be empty")
        if content is None or not isinstance(content, str) or not content.strip():
            raise ValueError("Content cannot be empty")
        if author is None or not isinstance(author, str):
            author = 'Anonymous'

        async with aiosqlite.connect('blog.db') as db:
            await db.execute(
                '''UPDATE posts SET title = ?, content = ?, author = ?, updated_at = CURRENT_TIMESTAMP
                   WHERE id = ?''',
                (title, content, author, post_id)
            )
            await db.commit()

            # Return the updated post
            updated_post = await get_post_by_id(post_id)
            if updated_post is None:
                raise Exception("Updated post could not be retrieved")
            return updated_post
    except aiosqlite.Error as e:
        raise Exception(f"Database error updating post: {str(e)}")
    except Exception as e:
        raise Exception(f"Error updating post: {str(e)}")


@endpoint("DELETE", "/api/posts/{post_id:int}")
async def delete_post(post_id: int) -> DeleteResponse:
    """
    Delete a blog post by ID
    """
    try:
        # Check if post exists first
        existing_post = await get_post_by_id(post_id)
        if existing_post is None:
            raise ValueError("Post not found")

        async with aiosqlite.connect('blog.db') as db:
            await db.execute('DELETE FROM posts WHERE id = ?', (post_id,))
            await db.commit()

        return {'message': 'Post deleted successfully'}
    except aiosqlite.Error as e:
        raise Exception(f"Database error deleting post: {str(e)}")
    except Exception as e:
        raise Exception(f"Error deleting post: {str(e)}")


# OpenAPI endpoint
async def openapi_json(request):
    # Generate schema on demand to ensure it's always up-to-date
    schema = schema_generator.get_schema(routes=app.routes)
    return JSONResponse(schema)


# Swagger UI endpoint
async def swagger_ui(request):
    swagger_html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>edu-blog API Documentation</title>
        <link rel="stylesheet" type="text/css" href="https://unpkg.com/swagger-ui-dist@latest/swagger-ui.css">
    </head>
    <body>
        <div id="swagger-ui"></div>
        <script src="https://unpkg.com/swagger-ui-dist@latest/swagger-ui-bundle.js"></script>
        <script>
            SwaggerUIBundle({
                url: '/openapi.json',
                dom_id: '#swagger-ui'
            });
        </script>
    </body>
    </html>
    """
    return HTMLResponse(swagger_html)


# Define routes - collect decorated endpoints
decorated_endpoints = [
    list_posts,
    get_post,
    create_post,
    update_post,
    delete_post,
    list_comments,
    get_comment,
    create_comment,
    update_comment,
    delete_comment
]

routes = []

# Add routes for decorated endpoints
for endpoint_func in decorated_endpoints:
    meta = getattr(endpoint_func, '_endpoint_meta', None)
    if meta:
        method = meta['method']
        path = meta['path']
        # Use the wrapped function from the metadata
        wrapped_func = meta['func']
        routes.append(Route(path, wrapped_func, methods=[method]))

# Add static routes
routes.extend([
    Route('/openapi.json', openapi_json, methods=['GET']),
    Route('/docs', swagger_ui, methods=['GET']),
    Mount('/', app=StaticFiles(directory='../frontend/public', html=True), name="static"),
])

# Custom middleware to handle TRACE requests properly
class TraceMethodMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["method"] == "TRACE":
            # For TRACE requests, return 405 with Allow header listing supported methods
            path = scope["path"]

            # Define allowed methods based on the path pattern
            if path.startswith("/api/posts/") and "/comments" in path:
                # Path like /api/posts/{id}/comments - supports GET, POST
                allowed_methods = ["GET", "POST", "HEAD", "OPTIONS"]
            elif "/comments/" in path and not path.endswith("/comments"):
                # Path like /api/comments/{id} - supports GET, PUT, DELETE
                allowed_methods = ["GET", "PUT", "DELETE", "HEAD", "OPTIONS"]
            elif path.startswith("/api/posts/") and path.count('/') >= 3:
                # Path like /api/posts/{id} - supports GET, PUT, DELETE
                allowed_methods = ["GET", "PUT", "DELETE", "HEAD", "OPTIONS"]
            elif path.startswith("/api/posts/"):
                # Path like /api/posts/ - supports GET, POST
                allowed_methods = ["GET", "POST", "HEAD", "OPTIONS"]
            elif path.startswith("/api/comments/"):
                # Path like /api/comments/ - supports GET
                allowed_methods = ["GET", "HEAD", "OPTIONS"]
            else:
                # Default for other paths
                allowed_methods = ["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"]

            async def send_response(message):
                if message["type"] == "http.response.start":
                    message["headers"] = [
                        (b"allow", ", ".join(allowed_methods).encode()),
                        (b"content-length", b"0")
                    ]
                    message["status"] = 405
                elif message["type"] == "http.response.body":
                    message["body"] = b""
                await send(message)

            await send_response({"type": "http.response.start"})
            await send_response({"type": "http.response.body", "more_body": False})
        else:
            await self.app(scope, receive, send)


# Add CORS middleware
middleware = [
    Middleware(TraceMethodMiddleware),  # Add trace method middleware first
    Middleware(CORSMiddleware,
               allow_origins=["*"],
               allow_credentials=True,
               allow_methods=["*"],
               allow_headers=["*"])
]

app = Starlette(routes=routes, middleware=middleware)

# Generate the schema after app creation
@app.on_event('startup')
async def startup_event():
    # Generate schema once on startup
    schema = schema_generator.get_schema(routes=app.routes)


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)
