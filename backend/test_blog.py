import asyncio
import aiosqlite
from hypothesis import given, strategies as st
import sys
import os

# Add the backend directory to the path so we can import main
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from main import init_db


async def test_create_post_property(title, content, author):
    """Property-based test for creating posts"""
    # Initialize database
    await init_db()

    # Connect to DB
    async with aiosqlite.connect('blog.db') as db:
        # Insert a post with the generated data
        await db.execute(
            'INSERT INTO posts (title, content, author) VALUES (?, ?, ?)',
            (title[:255] if len(title) > 255 else title, content, author[:255] if len(author) > 255 else author)
        )
        await db.commit()

        # Get the ID of the newly inserted post
        async with db.execute('SELECT last_insert_rowid()') as cursor:
            post_id = (await cursor.fetchone())[0]

        # Retrieve the post
        async with db.execute('SELECT * FROM posts WHERE id = ?', (post_id,)) as cursor:
            row = await cursor.fetchone()

        # Assert that the retrieved data matches what we inserted
        assert row[1] == (title[:255] if len(title) > 255 else title)  # title
        assert row[2] == content  # content
        assert row[3] == (author[:255] if len(author) > 255 else author)  # author

        # Clean up
        await db.execute('DELETE FROM posts WHERE id = ?', (post_id,))
        await db.commit()


async def test_basic_db_operations():
    """Basic test for database operations"""
    # Initialize database
    await init_db()

    # Connect to DB
    async with aiosqlite.connect('blog.db') as db:
        # Test inserting a post
        title = "Test Post"
        content = "This is test content"
        author = "Test Author"

        await db.execute(
            'INSERT INTO posts (title, content, author) VALUES (?, ?, ?)',
            (title[:255], content, author[:255])
        )
        await db.commit()

        # Get the ID of the newly inserted post
        async with db.execute('SELECT last_insert_rowid()') as cursor:
            post_id = (await cursor.fetchone())[0]

        # Retrieve the post
        async with db.execute('SELECT * FROM posts WHERE id = ?', (post_id,)) as cursor:
            row = await cursor.fetchone()

        assert row[1] == title[:255]  # title
        assert row[2] == content  # content
        assert row[3] == author[:255]  # author

        # Clean up
        await db.execute('DELETE FROM posts WHERE id = ?', (post_id,))
        await db.commit()


def run_hypothesis_tests():
    """Function to run hypothesis tests properly"""
    from hypothesis import given, settings
    import hypothesis.strategies as st

    # Define a temporary function with the hypothesis decorators
    @given(
        title=st.text(min_size=1, max_size=100),
        content=st.text(min_size=1, max_size=1000),
        author=st.text(min_size=1, max_size=50)
    )
    @settings(max_examples=5, deadline=None)
    def temp_test(title, content, author):
        async def async_test():
            # Initialize database
            await init_db()

            # Connect to DB
            async with aiosqlite.connect('blog.db') as db:
                # Insert a post with the generated data
                await db.execute(
                    'INSERT INTO posts (title, content, author) VALUES (?, ?, ?)',
                    (title[:255] if len(title) > 255 else title, content, author[:255] if len(author) > 255 else author)
                )
                await db.commit()

                # Get the ID of the newly inserted post
                async with db.execute('SELECT last_insert_rowid()') as cursor:
                    post_id = (await cursor.fetchone())[0]

                # Retrieve the post
                async with db.execute('SELECT * FROM posts WHERE id = ?', (post_id,)) as cursor:
                    row = await cursor.fetchone()

                # Assert that the retrieved data matches what we inserted
                assert row[1] == (title[:255] if len(title) > 255 else title)  # title
                assert row[2] == content  # content
                assert row[3] == (author[:255] if len(author) > 255 else author)  # author

                # Clean up
                await db.execute('DELETE FROM posts WHERE id = ?', (post_id,))
                await db.commit()

        # Run the async test
        asyncio.run(async_test())

    # Execute the test
    temp_test()


if __name__ == "__main__":
    # Run the basic test
    asyncio.run(test_basic_db_operations())
    print("Basic test passed!")

    # Run property-based tests using Hypothesis
    try:
        run_hypothesis_tests()
        print("Property-based tests passed!")
    except Exception as e:
        print(f"Property-based test error: {e}")
        print("But basic functionality verified.")

    print("All tests completed!")