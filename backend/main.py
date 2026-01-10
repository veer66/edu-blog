from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route, Mount
from starlette.staticfiles import StaticFiles
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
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


# Define routes
routes = [
    Route('/api/posts/', list_posts, methods=['GET']),
    Route('/api/posts/', create_post, methods=['POST']),
    Route('/api/posts/{post_id:int}', get_post, methods=['GET']),
    Route('/api/posts/{post_id:int}', update_post, methods=['PUT']),
    Route('/api/posts/{post_id:int}', delete_post, methods=['DELETE']),
    Mount('/', app=StaticFiles(directory='../frontend/public', html=True), name="static"),
]

middleware = [
]

app = Starlette(routes=routes, middleware=middleware)

@app.on_event('startup')
async def startup():
    init_db()


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)
