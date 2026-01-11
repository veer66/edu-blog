from comments.dto import Comment, CommentCreate, CommentUpdate
import aiosqlite
from shared.context import db_path_var
from typing import Union

# Define the columns for the comments table
COMMENT_COLUMNS = ["id", "post_id", "content", "author", "created_at", "updated_at"]
COMMENT_COLUMNS_WITHOUT_ID = ["post_id", "content", "author"]

# Type alias for Optional types
NoneType = type(None)


async def get_comments_by_post_id(post_id: int) -> list[Comment]:
    """Retrieve all comments for a specific post."""
    db_path = db_path_var.get()
    async with aiosqlite.connect(db_path) as db:
        async with db.execute(f'SELECT {", ".join(COMMENT_COLUMNS)} FROM comments WHERE post_id = ? ORDER BY created_at ASC', (post_id,)) as cursor:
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

async def get_comment_by_id(comment_id: int) -> Comment | None:
    """Retrieve a single comment by ID."""
    db_path = db_path_var.get()
    async with aiosqlite.connect(db_path) as db:
        async with db.execute(f'SELECT {", ".join(COMMENT_COLUMNS)} FROM comments WHERE id = ?', (comment_id,)) as cursor:
            row = await cursor.fetchone()

        if row is None:
            return None

        return {
            'id': row[0],
            'post_id': row[1],
            'content': row[2],
            'author': row[3],
            'created_at': row[4],
            'updated_at': row[5]
        }

async def create_comment(comment_data: CommentCreate) -> Comment:
    """Create a new comment in the database."""
    db_path = db_path_var.get()
    post_id = comment_data.get('post_id')
    content = comment_data.get('content')
    author = comment_data.get('author', 'Anonymous')

    async with aiosqlite.connect(db_path) as db:
        await db.execute(
            f'INSERT INTO comments ({", ".join(COMMENT_COLUMNS_WITHOUT_ID)}) VALUES (?, ?, ?)',
            (post_id, content, author)
        )
        await db.commit()

        # Get the ID of the newly inserted comment
        async with db.execute('SELECT last_insert_rowid()') as cursor:
            comment_id = (await cursor.fetchone())[0]

        # Return the created comment
        async with db.execute(f'SELECT {", ".join(COMMENT_COLUMNS)} FROM comments WHERE id = ?', (comment_id,)) as cursor:
            row = await cursor.fetchone()

        if row is None:
            raise Exception("Created comment could not be retrieved")

        created_comment = {
            'id': row[0],
            'post_id': row[1],
            'content': row[2],
            'author': row[3],
            'created_at': row[4],
            'updated_at': row[5]
        }

        return created_comment

async def update_comment(comment_id: int, comment_data: CommentUpdate) -> Comment:
    """Update an existing comment in the database."""
    db_path = db_path_var.get()
    content = comment_data.get('content')
    author = comment_data.get('author')

    async with aiosqlite.connect(db_path) as db:
        await db.execute(
            f'''UPDATE comments SET content = ?, author = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ?''',
            (content, author, comment_id)
        )
        await db.commit()

        # Return the updated comment
        updated_comment = await get_comment_by_id(comment_id)
        if updated_comment is None:
            raise Exception("Updated comment could not be retrieved")
        return updated_comment

async def delete_comment(comment_id: int) -> bool:
    """Delete a comment from the database."""
    db_path = db_path_var.get()
    async with aiosqlite.connect(db_path) as db:
        await db.execute('DELETE FROM comments WHERE id = ?', (comment_id,))
        await db.commit()

        # Check if the comment was actually deleted
        return True