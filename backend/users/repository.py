from users.dto import User, UserCreate, UserUpdate
from shared.auth import get_password_hash
import aiosqlite
from shared.context import db_path_var

# Define the columns for the users table
USER_COLUMNS = ["id", "username", "email", "password_hash", "created_at", "updated_at"]
USER_COLUMNS_WITHOUT_ID = ["username", "email", "password_hash"]
USER_COLUMNS_PUBLIC = ["id", "username", "email"]  # Columns that are returned to clients


async def get_all_users() -> list[User]:
    """Retrieve all users from the database."""
    db_path = db_path_var.get()
    async with aiosqlite.connect(db_path) as db:
        async with db.execute(f'SELECT {", ".join(USER_COLUMNS_PUBLIC)} FROM users ORDER BY created_at DESC') as cursor:
            rows = await cursor.fetchall()

        return list(map(lambda row: dict(zip(USER_COLUMNS_PUBLIC, row)), rows))


async def get_user_by_id(user_id: int) -> User | None:
    """Retrieve a single user by ID."""
    db_path = db_path_var.get()
    async with aiosqlite.connect(db_path) as db:
        async with db.execute(f'SELECT {", ".join(USER_COLUMNS_PUBLIC)} FROM users WHERE id = ?', (user_id,)) as cursor:
            row = await cursor.fetchone()

        if row is None:
            return None

        return dict(zip(USER_COLUMNS_PUBLIC, row))


async def get_user_by_username(username: str) -> User | None:
    """Retrieve a single user by username."""
    db_path = db_path_var.get()
    async with aiosqlite.connect(db_path) as db:
        async with db.execute(f'SELECT {", ".join(USER_COLUMNS_PUBLIC)} FROM users WHERE username = ?', (username,)) as cursor:
            row = await cursor.fetchone()

        if row is None:
            return None

        return dict(zip(USER_COLUMNS_PUBLIC, row))


async def create_user(user_data: UserCreate) -> User:
    """Create a new user in the database."""
    db_path = db_path_var.get()
    username = user_data.get('username')
    email = user_data.get('email')
    password = user_data.get('password')
    password_hash = await get_password_hash(password)

    async with aiosqlite.connect(db_path) as db:
        await db.execute(
            f'INSERT INTO users ({", ".join(USER_COLUMNS_WITHOUT_ID)}) VALUES (?, ?, ?)',
            (username, email, password_hash)
        )
        await db.commit()

        # Get the ID of the newly inserted user
        async with db.execute('SELECT last_insert_rowid()') as cursor:
            user_id = (await cursor.fetchone())[0]

        # Return the created user
        async with db.execute(f'SELECT {", ".join(USER_COLUMNS_PUBLIC)} FROM users WHERE id = ?', (user_id,)) as cursor:
            row = await cursor.fetchone()

        if row is None:
            raise Exception("Created user could not be retrieved")

        return dict(zip(USER_COLUMNS_PUBLIC, row))


async def update_user(user_id: int, user_data: UserUpdate) -> User:
    """Update an existing user in the database."""
    db_path = db_path_var.get()
    username = user_data.get('username')
    email = user_data.get('email')

    async with aiosqlite.connect(db_path) as db:
        await db.execute(
            '''UPDATE users SET username = ?, email = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ?''',
            (username, email, user_id)
        )
        await db.commit()

        # Return the updated user
        updated_user = await get_user_by_id(user_id)
        if updated_user is None:
            raise Exception("Updated user could not be retrieved")
        return updated_user


async def delete_user(user_id: int) -> bool:
    """Delete a user from the database."""
    db_path = db_path_var.get()
    async with aiosqlite.connect(db_path) as db:
        await db.execute('DELETE FROM users WHERE id = ?', (user_id,))
        await db.commit()

        # Check if the user was actually deleted
        return True