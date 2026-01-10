from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route, Mount
from starlette.staticfiles import StaticFiles
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
import sqlite3
import json
import datetime
from typing import Dict, List, Optional


# Database setup
def init_db():
    conn = sqlite3.connect('blog.db')
    cursor = conn.cursor()
    
    # Create posts table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            author TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()


def get_db_connection():
    conn = sqlite3.connect('blog.db')
    conn.row_factory = sqlite3.Row  # This enables column access by name
    return conn


# API Routes
async def list_posts(request):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM posts ORDER BY created_at DESC')
    rows = cursor.fetchall()
    
    posts = []
    for row in rows:
        posts.append({
            'id': row['id'],
            'title': row['title'],
            'content': row['content'],
            'author': row['author'],
            'created_at': row['created_at'],
            'updated_at': row['updated_at']
        })
    
    conn.close()
    return JSONResponse(posts)


async def get_post(request):
    post_id = int(request.path_params['post_id'])
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM posts WHERE id = ?', (post_id,))
    row = cursor.fetchone()
    
    if row is None:
        return JSONResponse({'error': 'Post not found'}, status_code=404)
    
    post = {
        'id': row['id'],
        'title': row['title'],
        'content': row['content'],
        'author': row['author'],
        'created_at': row['created_at'],
        'updated_at': row['updated_at']
    }
    
    conn.close()
    return JSONResponse(post)


async def create_post(request):
    data = await request.json()
    
    title = data.get('title')
    content = data.get('content')
    author = data.get('author', 'Anonymous')
    
    if not title or not content:
        return JSONResponse({'error': 'Title and content are required'}, status_code=400)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute(
        'INSERT INTO posts (title, content, author) VALUES (?, ?, ?)',
        (title, content, author)
    )
    post_id = cursor.lastrowid
    
    conn.commit()
    conn.close()
    
    # Return the created post
    return JSONResponse({
        'id': post_id,
        'title': title,
        'content': content,
        'author': author,
        'created_at': str(datetime.datetime.now()),
        'updated_at': str(datetime.datetime.now())
    }, status_code=201)


async def update_post(request):
    post_id = int(request.path_params['post_id'])
    data = await request.json()
    
    title = data.get('title')
    content = data.get('content')
    author = data.get('author')
    
    if not title or not content:
        return JSONResponse({'error': 'Title and content are required'}, status_code=400)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute(
        '''UPDATE posts SET title = ?, content = ?, author = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ?''',
        (title, content, author, post_id)
    )
    
    if cursor.rowcount == 0:
        conn.close()
        return JSONResponse({'error': 'Post not found'}, status_code=404)
    
    conn.commit()
    conn.close()
    
    # Return the updated post
    return JSONResponse({
        'id': post_id,
        'title': title,
        'content': content,
        'author': author,
        'created_at': str(datetime.datetime.now()),  # This would normally be the original creation date
        'updated_at': str(datetime.datetime.now())
    })


async def delete_post(request):
    post_id = int(request.path_params['post_id'])
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM posts WHERE id = ?', (post_id,))
    
    if cursor.rowcount == 0:
        conn.close()
        return JSONResponse({'error': 'Post not found'}, status_code=404)
    
    conn.commit()
    conn.close()
    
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
    init_db()


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)