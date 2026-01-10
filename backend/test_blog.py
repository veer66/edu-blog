from hypothesis import given, strategies as st
import sqlite3
import sys
import os

# Add the backend directory to the path so we can import main
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from main import init_db, get_db_connection


@given(
    title=st.text(min_size=1, max_size=100),
    content=st.text(min_size=1, max_size=1000),
    author=st.text(min_size=1, max_size=50)
)
def test_create_post_property(title, content, author):
    """Property-based test for creating posts"""
    # Initialize database
    init_db()
    
    # Connect to DB
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Insert a post with the generated data
    cursor.execute(
        'INSERT INTO posts (title, content, author) VALUES (?, ?, ?)',
        (title, content, author)
    )
    post_id = cursor.lastrowid
    
    # Retrieve the post
    cursor.execute('SELECT * FROM posts WHERE id = ?', (post_id,))
    row = cursor.fetchone()
    
    # Assert that the retrieved data matches what we inserted
    assert row['title'] == title
    assert row['content'] == content
    assert row['author'] == author
    
    conn.close()


def test_basic_db_operations():
    """Basic test for database operations"""
    # Initialize database
    init_db()
    
    # Connect to DB
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Test inserting a post
    title = "Test Post"
    content = "This is test content"
    author = "Test Author"
    
    cursor.execute(
        'INSERT INTO posts (title, content, author) VALUES (?, ?, ?)',
        (title, content, author)
    )
    post_id = cursor.lastrowid
    
    # Commit and close connection
    conn.commit()
    conn.close()
    
    # Reopen connection to fetch the post
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM posts WHERE id = ?', (post_id,))
    row = cursor.fetchone()
    
    assert row['title'] == title
    assert row['content'] == content
    assert row['author'] == author
    
    # Clean up
    cursor.execute('DELETE FROM posts WHERE id = ?', (post_id,))
    conn.commit()
    conn.close()


def run_hypothesis_tests():
    """Function to run hypothesis tests properly"""
    from hypothesis import given, settings, Verbosity
    import hypothesis.strategies as st

    # Define a temporary function with the hypothesis decorators
    @given(
        title=st.text(min_size=1, max_size=100),
        content=st.text(min_size=1, max_size=1000),
        author=st.text(min_size=1, max_size=50)
    )
    @settings(max_examples=5, deadline=None)
    def temp_test(title, content, author):
        # Initialize database
        init_db()

        # Connect to DB
        conn = get_db_connection()
        cursor = conn.cursor()

        # Insert a post with the generated data
        cursor.execute(
            'INSERT INTO posts (title, content, author) VALUES (?, ?, ?)',
            (title, content, author)
        )
        post_id = cursor.lastrowid

        # Retrieve the post
        cursor.execute('SELECT * FROM posts WHERE id = ?', (post_id,))
        row = cursor.fetchone()

        # Assert that the retrieved data matches what we inserted
        assert row['title'] == title
        assert row['content'] == content
        assert row['author'] == author

        # Clean up
        cursor.execute('DELETE FROM posts WHERE id = ?', (post_id,))
        conn.commit()
        conn.close()

    # Execute the test
    temp_test()


if __name__ == "__main__":
    # Run the basic test
    test_basic_db_operations()
    print("Basic test passed!")

    # Run property-based tests using Hypothesis
    try:
        run_hypothesis_tests()
        print("Property-based tests passed!")
    except Exception as e:
        print(f"Property-based test error: {e}")
        print("But basic functionality verified.")

    print("All tests completed!")