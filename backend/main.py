from starlette.applications import Starlette
from starlette.responses import JSONResponse, HTMLResponse
from starlette.routing import Route, Mount
from starlette.staticfiles import StaticFiles
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
import aiosqlite
import datetime
from typing import Dict, List, Optional
import os
import json
from jsonschema import validate, ValidationError


# JSON Schemas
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


# Database setup
async def init_db():
    async with aiosqlite.connect('blog.db') as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                author TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        await db.commit()


# API Routes
async def list_posts(request):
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

        return JSONResponse(posts)


async def get_post(request):
    post_id = int(request.path_params['post_id'])

    async with aiosqlite.connect('blog.db') as db:
        async with db.execute('SELECT * FROM posts WHERE id = ?', (post_id,)) as cursor:
            row = await cursor.fetchone()

        if row is None:
            return JSONResponse({'error': 'Post not found'}, status_code=404)

        post = {
            'id': row[0],
            'title': row[1],
            'content': row[2],
            'author': row[3],
            'created_at': row[4],
            'updated_at': row[5]
        }

        return JSONResponse(post)


async def create_post(request):
    try:
        data = await request.json()
    except Exception:
        return JSONResponse({'error': 'Invalid JSON'}, status_code=400)

    # Validate the incoming data against the schema
    try:
        validate(instance=data, schema=POST_SCHEMA)
    except ValidationError as e:
        return JSONResponse({'error': f'Validation error: {e.message}'}, status_code=400)

    title = data.get('title')
    content = data.get('content')
    author = data.get('author', 'Anonymous')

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

        return JSONResponse({
            'id': row[0],
            'title': row[1],
            'content': row[2],
            'author': row[3],
            'created_at': row[4],
            'updated_at': row[5]
        }, status_code=201)


async def update_post(request):
    post_id = int(request.path_params['post_id'])

    try:
        data = await request.json()
    except Exception:
        return JSONResponse({'error': 'Invalid JSON'}, status_code=400)

    # Validate the incoming data against the update schema
    try:
        validate(instance=data, schema=POST_UPDATE_SCHEMA)
    except ValidationError as e:
        return JSONResponse({'error': f'Validation error: {e.message}'}, status_code=400)

    title = data.get('title')
    content = data.get('content')
    author = data.get('author')

    async with aiosqlite.connect('blog.db') as db:
        async with db.execute('SELECT id FROM posts WHERE id = ?', (post_id,)) as cursor:
            row = await cursor.fetchone()

        if row is None:
            return JSONResponse({'error': 'Post not found'}, status_code=404)

        await db.execute(
            '''UPDATE posts SET title = ?, content = ?, author = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ?''',
            (title, content, author, post_id)
        )
        await db.commit()

        # Return the updated post
        async with db.execute('SELECT * FROM posts WHERE id = ?', (post_id,)) as cursor:
            row = await cursor.fetchone()

        return JSONResponse({
            'id': row[0],
            'title': row[1],
            'content': row[2],
            'author': row[3],
            'created_at': row[4],
            'updated_at': row[5]
        })


async def delete_post(request):
    post_id = int(request.path_params['post_id'])

    async with aiosqlite.connect('blog.db') as db:
        async with db.execute('SELECT id FROM posts WHERE id = ?', (post_id,)) as cursor:
            row = await cursor.fetchone()

        if row is None:
            return JSONResponse({'error': 'Post not found'}, status_code=404)

        await db.execute('DELETE FROM posts WHERE id = ?', (post_id,))
        await db.commit()

        return JSONResponse({'message': 'Post deleted successfully'})


# OpenAPI Schema Definition
def get_openapi_schema():
    return {
        "openapi": "3.0.0",
        "info": {
            "title": "edu-blog API",
            "description": "API for the edu-blog platform",
            "version": "1.0.0"
        },
        "paths": {
            "/api/posts/": {
                "get": {
                    "summary": "List all posts",
                    "responses": {
                        "200": {
                            "description": "List of blog posts",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {
                                            "$ref": "#/components/schemas/Post"
                                        }
                                    }
                                }
                            }
                        }
                    }
                },
                "post": {
                    "summary": "Create a new post",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "$ref": "#/components/schemas/NewPost"
                                }
                            }
                        }
                    },
                    "responses": {
                        "201": {
                            "description": "Post created successfully",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "$ref": "#/components/schemas/Post"
                                    }
                                }
                            }
                        },
                        "400": {
                            "description": "Validation error",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "$ref": "#/components/schemas/Error"
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/api/posts/{post_id}": {
                "get": {
                    "summary": "Get a specific post",
                    "parameters": [
                        {
                            "name": "post_id",
                            "in": "path",
                            "required": True,
                            "schema": {
                                "type": "integer"
                            }
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "A single blog post",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "$ref": "#/components/schemas/Post"
                                    }
                                }
                            }
                        },
                        "404": {
                            "description": "Post not found"
                        }
                    }
                },
                "put": {
                    "summary": "Update a specific post",
                    "parameters": [
                        {
                            "name": "post_id",
                            "in": "path",
                            "required": True,
                            "schema": {
                                "type": "integer"
                            }
                        }
                    ],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "$ref": "#/components/schemas/UpdatePost"
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Post updated successfully",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "$ref": "#/components/schemas/Post"
                                    }
                                }
                            }
                        },
                        "400": {
                            "description": "Validation error",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "$ref": "#/components/schemas/Error"
                                    }
                                }
                            }
                        },
                        "404": {
                            "description": "Post not found"
                        }
                    }
                },
                "delete": {
                    "summary": "Delete a specific post",
                    "parameters": [
                        {
                            "name": "post_id",
                            "in": "path",
                            "required": True,
                            "schema": {
                                "type": "integer"
                            }
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Post deleted successfully",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "$ref": "#/components/schemas/DeleteResponse"
                                    }
                                }
                            }
                        },
                        "404": {
                            "description": "Post not found"
                        }
                    }
                }
            }
        },
        "components": {
            "schemas": {
                "Post": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Unique identifier for the post"},
                        "title": {"type": "string", "description": "Title of the post"},
                        "content": {"type": "string", "description": "Content of the post"},
                        "author": {"type": "string", "description": "Author of the post"},
                        "created_at": {"type": "string", "format": "date-time", "description": "Creation timestamp"},
                        "updated_at": {"type": "string", "format": "date-time", "description": "Last update timestamp"}
                    },
                    "required": ["id", "title", "content", "author", "created_at", "updated_at"]
                },
                "NewPost": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string", "minLength": 1, "maxLength": 255, "description": "Title of the post"},
                        "content": {"type": "string", "minLength": 1, "description": "Content of the post"},
                        "author": {"type": "string", "minLength": 1, "maxLength": 255, "description": "Author of the post (optional)"}
                    },
                    "required": ["title", "content"]
                },
                "UpdatePost": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string", "minLength": 1, "maxLength": 255, "description": "Title of the post"},
                        "content": {"type": "string", "minLength": 1, "description": "Content of the post"},
                        "author": {"type": "string", "minLength": 1, "maxLength": 255, "description": "Author of the post (optional)"}
                    },
                    "required": ["title", "content"]
                },
                "Error": {
                    "type": "object",
                    "properties": {
                        "error": {"type": "string", "description": "Error message"}
                    },
                    "required": ["error"]
                },
                "DeleteResponse": {
                    "type": "object",
                    "properties": {
                        "message": {"type": "string", "description": "Success message"}
                    },
                    "required": ["message"]
                }
            }
        }
    }


# OpenAPI endpoint
async def openapi_json(request):
    return JSONResponse(get_openapi_schema())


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


# Define routes
routes = [
    Route('/api/posts/', list_posts, methods=['GET']),
    Route('/api/posts/', create_post, methods=['POST']),
    Route('/api/posts/{post_id:int}', get_post, methods=['GET']),
    Route('/api/posts/{post_id:int}', update_post, methods=['PUT']),
    Route('/api/posts/{post_id:int}', delete_post, methods=['DELETE']),
    Route('/openapi.json', openapi_json, methods=['GET']),
    Route('/docs', swagger_ui, methods=['GET']),
    Mount('/', app=StaticFiles(directory='../frontend/public', html=True), name="static"),
]

# Add CORS middleware
middleware = [
    Middleware(CORSMiddleware,
               allow_origins=["*"],
               allow_credentials=True,
               allow_methods=["*"],
               allow_headers=["*"])
]

app = Starlette(routes=routes, middleware=middleware)

@app.on_event('startup')
async def startup():
    await init_db()


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)
