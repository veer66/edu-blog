from posts.dto import Post, PostCreate, PostUpdate
import aiosqlite
from shared.context import db_path_var
from typing import Union

# Define the columns for the posts table
POST_COLUMNS = ["id", "title", "content", "author", "created_at", "updated_at"]
POST_COLUMNS_WITHOUT_ID = ["title", "content", "author"]

# Type alias for Optional types
NoneType = type(None)


async def get_all_posts() -> list[Post]:
    """Retrieve all posts from the database."""
    db_path = db_path_var.get()
    async with aiosqlite.connect(db_path) as db:
        async with db.execute(f'SELECT {", ".join(POST_COLUMNS)} FROM posts ORDER BY created_at DESC') as cursor:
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
    """Retrieve a single post by ID."""
    db_path = db_path_var.get()
    async with aiosqlite.connect(db_path) as db:
        async with db.execute(f'SELECT {", ".join(POST_COLUMNS)} FROM posts WHERE id = ?', (post_id,)) as cursor:
            row = await cursor.fetchone()

        if row is None:
            return None

        return {
            'id': row[0],
            'title': row[1],
            'content': row[2],
            'author': row[3],
            'created_at': row[4],
            'updated_at': row[5]
        }

async def create_post(post_data: PostCreate) -> Post:
    """Create a new post in the database."""
    db_path = db_path_var.get()
    title = post_data.get('title')
    content = post_data.get('content')
    author = post_data.get('author', 'Anonymous')

    async with aiosqlite.connect(db_path) as db:
        await db.execute(
            f'INSERT INTO posts ({", ".join(POST_COLUMNS_WITHOUT_ID)}) VALUES (?, ?, ?)',
            (title, content, author)
        )
        await db.commit()

        # Get the ID of the newly inserted post
        async with db.execute('SELECT last_insert_rowid()') as cursor:
            post_id = (await cursor.fetchone())[0]

        # Return the created post
        async with db.execute(f'SELECT {", ".join(POST_COLUMNS)} FROM posts WHERE id = ?', (post_id,)) as cursor:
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

async def update_post(post_id: int, post_data: PostUpdate) -> Post:
    """Update an existing post in the database."""
    db_path = db_path_var.get()
    title = post_data.get('title')
    content = post_data.get('content')
    author = post_data.get('author')

    async with aiosqlite.connect(db_path) as db:
        await db.execute(
            f'''UPDATE posts SET title = ?, content = ?, author = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ?''',
            (title, content, author, post_id)
        )
        await db.commit()

        # Return the updated post
        updated_post = await get_post_by_id(post_id)
        if updated_post is None:
            raise Exception("Updated post could not be retrieved")
        return updated_post

async def delete_post(post_id: int) -> bool:
    """Delete a post from the database."""
    db_path = db_path_var.get()
    async with aiosqlite.connect(db_path) as db:
        await db.execute('DELETE FROM posts WHERE id = ?', (post_id,))
        await db.commit()

        # Check if the post was actually deleted
        return True