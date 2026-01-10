from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route, Mount
from starlette.staticfiles import StaticFiles
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from models import SessionLocal, Post
from sqlalchemy.orm import Session
import datetime
from typing import Dict, List, Optional


# Database setup
def init_db():
    from models import engine
    from models import Base
    Base.metadata.create_all(bind=engine)


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db_connection():
    from models import engine
    return engine.connect()


# API Routes
async def list_posts(request):
    from models import SessionLocal
    db = SessionLocal()
    try:
        posts = db.query(Post).order_by(Post.created_at.desc()).all()
        posts_dict = []
        for post in posts:
            posts_dict.append({
                'id': post.id,
                'title': post.title,
                'content': post.content,
                'author': post.author,
                'created_at': post.created_at.isoformat() if post.created_at else None,
                'updated_at': post.updated_at.isoformat() if post.updated_at else None
            })
        return JSONResponse(posts_dict)
    finally:
        db.close()


async def get_post(request):
    from models import SessionLocal
    post_id = int(request.path_params['post_id'])

    db = SessionLocal()
    try:
        post = db.query(Post).filter(Post.id == post_id).first()

        if post is None:
            return JSONResponse({'error': 'Post not found'}, status_code=404)

        post_dict = {
            'id': post.id,
            'title': post.title,
            'content': post.content,
            'author': post.author,
            'created_at': post.created_at.isoformat() if post.created_at else None,
            'updated_at': post.updated_at.isoformat() if post.updated_at else None
        }

        return JSONResponse(post_dict)
    finally:
        db.close()


async def create_post(request):
    from models import SessionLocal
    data = await request.json()

    title = data.get('title')
    content = data.get('content')
    author = data.get('author', 'Anonymous')

    if not title or not content:
        return JSONResponse({'error': 'Title and content are required'}, status_code=400)

    db = SessionLocal()
    try:
        post = Post(title=title, content=content, author=author)
        db.add(post)
        db.commit()
        db.refresh(post)

        # Return the created post
        return JSONResponse({
            'id': post.id,
            'title': post.title,
            'content': post.content,
            'author': post.author,
            'created_at': post.created_at.isoformat() if post.created_at else None,
            'updated_at': post.updated_at.isoformat() if post.updated_at else None
        }, status_code=201)
    finally:
        db.close()


async def update_post(request):
    from models import SessionLocal
    post_id = int(request.path_params['post_id'])
    data = await request.json()

    title = data.get('title')
    content = data.get('content')
    author = data.get('author')

    if not title or not content:
        return JSONResponse({'error': 'Title and content are required'}, status_code=400)

    db = SessionLocal()
    try:
        post = db.query(Post).filter(Post.id == post_id).first()

        if post is None:
            db.close()
            return JSONResponse({'error': 'Post not found'}, status_code=404)

        post.title = title
        post.content = content
        post.author = author
        # Note: SQLAlchemy will handle updated_at automatically if we set it up properly in the model

        db.commit()
        db.refresh(post)

        # Return the updated post
        return JSONResponse({
            'id': post.id,
            'title': post.title,
            'content': post.content,
            'author': post.author,
            'created_at': post.created_at.isoformat() if post.created_at else None,
            'updated_at': post.updated_at.isoformat() if post.updated_at else None
        })
    finally:
        db.close()


async def delete_post(request):
    from models import SessionLocal
    post_id = int(request.path_params['post_id'])

    db = SessionLocal()
    try:
        post = db.query(Post).filter(Post.id == post_id).first()

        if post is None:
            db.close()
            return JSONResponse({'error': 'Post not found'}, status_code=404)

        db.delete(post)
        db.commit()

        return JSONResponse({'message': 'Post deleted successfully'})
    finally:
        db.close()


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