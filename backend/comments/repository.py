from typing import List, Optional
from comments.dto import Comment, CommentCreate, CommentUpdate
import aiosqlite


class CommentsRepository:
    def __init__(self, db_path: str = "blog.db"):
        self.db_path = db_path

    async def get_comments_by_post_id(self, post_id: int) -> List[Comment]:
        """Retrieve all comments for a specific post."""
        async with aiosqlite.connect(self.db_path) as db:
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

    async def get_comment_by_id(self, comment_id: int) -> Optional[Comment]:
        """Retrieve a single comment by ID."""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('SELECT * FROM comments WHERE id = ?', (comment_id,)) as cursor:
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

    async def create_comment(self, comment_data: CommentCreate) -> Comment:
        """Create a new comment in the database."""
        post_id = comment_data.get('post_id')
        content = comment_data.get('content')
        author = comment_data.get('author', 'Anonymous')

        async with aiosqlite.connect(self.db_path) as db:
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

    async def update_comment(self, comment_id: int, comment_data: CommentUpdate) -> Comment:
        """Update an existing comment in the database."""
        content = comment_data.get('content')
        author = comment_data.get('author')

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                '''UPDATE comments SET content = ?, author = ?, updated_at = CURRENT_TIMESTAMP
                   WHERE id = ?''',
                (content, author, comment_id)
            )
            await db.commit()

            # Return the updated comment
            updated_comment = await self.get_comment_by_id(comment_id)
            if updated_comment is None:
                raise Exception("Updated comment could not be retrieved")
            return updated_comment

    async def delete_comment(self, comment_id: int) -> bool:
        """Delete a comment from the database."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('DELETE FROM comments WHERE id = ?', (comment_id,))
            await db.commit()

            # Check if the comment was actually deleted
            return True