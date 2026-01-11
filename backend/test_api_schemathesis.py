import schemathesis
import schemathesis.openapi
import pytest
from main import app, schema_generator
import tempfile
import json
import os


# Generate the schema and load it for Schemathesis to use
def get_schema():
    schema = schema_generator.get_schema(routes=app.routes)
    # Create a temporary file with the schema
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(schema, f)
        temp_path = f.name
    
    # Load the schema from the temporary file
    loaded_schema = schemathesis.openapi.from_path(temp_path)
    
    # Clean up the temporary file
    os.unlink(temp_path)
    
    return loaded_schema


schema = get_schema()


# Test that the schema is valid and can be used by Schemathesis
def test_schema_validity():
    """Test that the generated schema is valid and can be processed by Schemathesis."""
    # Verify basic schema structure
    schema_obj = schema_generator.get_schema(routes=app.routes)
    assert 'openapi' in schema_obj
    assert schema_obj['openapi'] == '3.0.0'
    assert 'paths' in schema_obj
    assert 'components' in schema_obj
    
    # Verify we have the expected endpoints
    paths = schema_obj['paths']
    assert '/api/posts/' in paths
    assert '/api/posts/{post_id}' in paths


# Test that Schemathesis can process the schema
def test_schemathesis_schema_loading():
    """Test that Schemathesis can load and process the schema."""
    # The schema should have operations
    operations_count = sum(len(methods) for _, methods in schema.items())
    assert operations_count > 0, "Schema should have at least one operation"
    
    # Verify we have the expected operations
    expected_paths = ['/api/posts/', '/api/posts/{post_id}']
    for path in expected_paths:
        assert path in [p for p, _ in schema.items()], f"Path {path} should be in schema"


# Test that the schema contains the expected endpoints
def test_expected_endpoints_exist():
    """Test that the schema contains the expected API endpoints."""
    # Check that we have the expected paths in the schema
    paths = [path for path, _ in schema.items()]
    assert '/api/posts/' in paths
    assert '/api/posts/{post_id}' in paths
    
    # Check that each path has the expected methods
    posts_methods = [method for method, _ in schema['/api/posts/'].items()]
    assert 'GET' in [m.upper() for m in posts_methods]
    assert 'POST' in [m.upper() for m in posts_methods]
    
    post_detail_methods = [method for method, _ in schema['/api/posts/{post_id}'].items()]
    assert 'GET' in [m.upper() for m in post_detail_methods]
    assert 'PUT' in [m.upper() for m in post_detail_methods]
    assert 'DELETE' in [m.upper() for m in post_detail_methods]


# Test that the schema components are properly defined
def test_schema_components():
    """Test that the schema has the expected components."""
    schema_obj = schema_generator.get_schema(routes=app.routes)
    components = schema_obj.get('components', {})
    schemas = components.get('schemas', {})
    
    # Check that we have the expected schemas generated from TypedDict
    expected_schemas = ['PostCreate', 'PostUpdate', 'Post', 'DeleteResponse', 'ErrorResponse']
    for schema_name in expected_schemas:
        assert schema_name in schemas, f"Missing schema: {schema_name}"


# Test that the decorator properly generates operation IDs and metadata
def test_decorator_metadata():
    """Test that the @endpoint decorator properly adds metadata."""
    from main import create_post, get_post, update_post, delete_post, list_posts
    
    # Check that decorated functions have the expected metadata
    decorated_functions = [create_post, get_post, update_post, delete_post, list_posts]
    
    for func in decorated_functions:
        assert hasattr(func, '_endpoint_meta'), f"{func.__name__} should have endpoint metadata"
        meta = func._endpoint_meta
        assert 'method' in meta, f"{func.__name__} should have method in metadata"
        assert 'path' in meta, f"{func.__name__} should have path in metadata"
        assert 'func' in meta, f"{func.__name__} should have func in metadata"


# Test that the schema operations have expected properties
def test_schema_operations_properties():
    """Test that the schema operations have expected properties."""
    # Get an operation to test
    posts_get_op = schema['/api/posts/']['GET']

    # Verify the operation has the expected properties
    assert hasattr(posts_get_op, 'method')
    assert posts_get_op.method.upper() == 'GET'
    assert posts_get_op.path == '/api/posts/'