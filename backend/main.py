from starlette.applications import Starlette
from starlette.responses import JSONResponse, HTMLResponse
from starlette.routing import Route, Mount
from starlette.staticfiles import StaticFiles
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.schemas import SchemaGenerator
import aiosqlite
import datetime
from typing import Dict, List, Optional, get_type_hints, get_origin, get_args, TypedDict
import os
import json
from jsonschema import validate
import inspect
import functools

# Define ValidationError for our custom validation
class ValidationError(Exception):
    pass


# Decorator for defining endpoints with type annotations
def endpoint(method: str, path: str):
    """
    Decorator to define API endpoints with type annotations.

    Usage:
    @endpoint("POST", "/posts/{post_id:int}")
    async def update_post(post: PostUpdate) -> PostUpdateResponse:
        ...
    """
    def decorator(func):
        # Get type hints for the function
        try:
            type_hints = get_type_hints(func)
        except Exception:
            # If there's an issue getting type hints, use empty dict
            type_hints = {}

        # Extract input and output types
        param_types = {}
        for name, param in inspect.signature(func).parameters.items():
            if name != 'request':  # Skip the request parameter
                param_types[name] = type_hints.get(name)

        return_type = type_hints.get('return', None)

        # Convert TypedDict to JSON schema
        def typed_dict_to_schema(typed_dict_type):
            if not hasattr(typed_dict_type, '__annotations__'):
                return {}

            properties = {}
            required = []

            for field_name, field_type in typed_dict_type.__annotations__.items():
                # Handle basic types
                if field_type == str:
                    field_schema = {"type": "string"}
                elif field_type == int:
                    field_schema = {"type": "integer"}
                elif field_type == float:
                    field_schema = {"type": "number"}
                elif field_type == bool:
                    field_schema = {"type": "boolean"}
                elif hasattr(field_type, '__origin__') and field_type.__origin__ is list:
                    # Handle List[T]
                    inner_type = field_type.__args__[0] if field_type.__args__ else {}
                    field_schema = {"type": "array", "items": typed_dict_to_schema(inner_type) if hasattr(inner_type, '__annotations__') else {}}
                elif hasattr(field_type, '__args__') and len(field_type.__args__) > 0:
                    # Handle Optional[T] and similar
                    inner_type = field_type.__args__[0]
                    if inner_type == str:
                        field_schema = {"type": "string"}
                    elif inner_type == int:
                        field_schema = {"type": "integer"}
                    elif inner_type == float:
                        field_schema = {"type": "number"}
                    elif inner_type == bool:
                        field_schema = {"type": "boolean"}
                    elif hasattr(inner_type, '__annotations__'):
                        field_schema = typed_dict_to_schema(inner_type)
                    else:
                        field_schema = {"type": "object", "properties": {}}
                elif hasattr(field_type, '__annotations__'):
                    # Handle complex types like TypedDict
                    field_schema = typed_dict_to_schema(field_type)
                else:
                    # For other complex types, default to object
                    field_schema = {"type": "object", "properties": {}}

                properties[field_name] = field_schema
                required.append(field_name)

            return {
                "type": "object",
                "properties": properties,
                "required": required
            }

        # Create validators based on TypedDict annotations
        def create_typeddict_validator(typed_dict_type):
            """Create a validator function based on TypedDict annotations."""
            if not hasattr(typed_dict_type, '__annotations__'):
                return lambda data: data  # No validation if no annotations

            def validate(data):
                # Basic type validation based on annotations
                for field_name, field_type in typed_dict_type.__annotations__.items():
                    if field_name not in data:
                        # Check if field is required (not Optional)
                        if hasattr(field_type, '__origin__') and field_type.__origin__ is not type(None):
                            # This is a simplification - in real usage, Optional would be handled differently
                            if field_name in typed_dict_type.__annotations__:  # If it's in annotations, it's required unless Optional
                                raise ValidationError(f"Missing required field: {field_name}")
                        continue

                    value = data[field_name]

                    # Validate based on type annotation
                    if field_type == str:
                        if not isinstance(value, str):
                            raise ValidationError(f"Field {field_name} must be a string, got {type(value).__name__}")
                    elif field_type == int:
                        if not isinstance(value, int):
                            raise ValidationError(f"Field {field_name} must be an integer, got {type(value).__name__}")
                    elif field_type == float:
                        if not isinstance(value, (int, float)):  # floats can come as ints from JSON
                            raise ValidationError(f"Field {field_name} must be a number, got {type(value).__name__}")
                    elif field_type == bool:
                        if not isinstance(value, bool):
                            raise ValidationError(f"Field {field_name} must be a boolean, got {type(value).__name__}")
                    elif hasattr(field_type, '__origin__') and field_type.__origin__ is list:
                        if not isinstance(value, list):
                            raise ValidationError(f"Field {field_name} must be a list, got {type(value).__name__}")
                        # Optionally validate list elements if element type is specified
                        if hasattr(field_type, '__args__') and field_type.__args__:
                            inner_type = field_type.__args__[0]
                            if hasattr(inner_type, '__annotations__'):  # If it's a TypedDict
                                inner_validator = create_typeddict_validator(inner_type)
                                for i, item in enumerate(value):
                                    try:
                                        inner_validator(item)
                                    except ValidationError as e:
                                        raise ValidationError(f"Item {i} in field {field_name} validation error: {e}")
                    elif hasattr(field_type, '__args__') and len(field_type.__args__) > 0:
                        # Handle Optional[T] and similar
                        inner_type = field_type.__args__[0]
                        if inner_type == str and not isinstance(value, str):
                            raise ValidationError(f"Field {field_name} must be a string, got {type(value).__name__}")
                        elif inner_type == int and not isinstance(value, int):
                            raise ValidationError(f"Field {field_name} must be an integer, got {type(value).__name__}")
                        elif inner_type == float and not isinstance(value, (int, float)):
                            raise ValidationError(f"Field {field_name} must be a number, got {type(value).__name__}")
                        elif inner_type == bool and not isinstance(value, bool):
                            raise ValidationError(f"Field {field_name} must be a boolean, got {type(value).__name__}")
                        elif hasattr(inner_type, '__annotations__'):  # Nested TypedDict
                            inner_validator = create_typeddict_validator(inner_type)
                            inner_validator(value)

                return data

            return validate

        # Create a wrapper function that handles the request/response
        async def wrapper(request):
            # Get the actual parameters from the request
            params = {}

            # Extract path parameters
            path_param_names = []
            for param_name in request.path_params:
                if param_name in param_types:
                    param_type = param_types[param_name]
                    if param_type == int:
                        params[param_name] = int(request.path_params[param_name])
                    else:
                        params[param_name] = request.path_params[param_name]
                    path_param_names.append(param_name)

            # Extract body parameters if there's a body parameter in the function
            actual_body_param_name = None
            actual_body_param_type = None
            for name, param_type in param_types.items():
                if name not in path_param_names:  # Not a path parameter
                    actual_body_param_name = name
                    actual_body_param_type = param_type
                    break

            # If there's a body parameter, parse the request body
            if actual_body_param_name and actual_body_param_type:
                try:
                    request_body = await request.json()
                except Exception:
                    return JSONResponse({'error': 'Invalid JSON'}, status_code=400)

                # Validate against the TypedDict schema if it's a TypedDict
                if hasattr(actual_body_param_type, '__annotations__'):
                    # Use the more sophisticated validator based on TypedDict
                    try:
                        validator = create_typeddict_validator(actual_body_param_type)
                        validated_data = validator(request_body)
                        params[actual_body_param_name] = validated_data
                    except ValidationError as e:
                        return JSONResponse({'error': f'Validation error: {str(e)}'}, status_code=400)
                else:
                    # Fallback to basic JSON schema validation
                    body_schema = typed_dict_to_schema(actual_body_param_type)
                    if body_schema:  # Only validate if we have a schema
                        try:
                            validate(instance=request_body, schema=body_schema)
                        except ValidationError as e:
                            return JSONResponse({'error': f'Validation error: {e.message}'}, status_code=400)

                    params[actual_body_param_name] = request_body

            try:
                # Call the original function with the extracted parameters
                result = await func(**params)

                # Return the result as JSON
                return JSONResponse(result)
            except ValueError as e:
                # Handle ValueError exceptions (like "Post not found")
                return JSONResponse({'error': str(e)}, status_code=404)
            except Exception as e:
                # Handle other exceptions
                return JSONResponse({'error': f'Server error: {str(e)}'}, status_code=500)

        # Manually set the signature to show it takes a request parameter
        sig = inspect.signature(wrapper)
        # Create a new signature with just the request parameter
        new_params = [inspect.Parameter('request', inspect.Parameter.POSITIONAL_OR_KEYWORD)]
        new_sig = sig.replace(parameters=new_params)
        wrapper.__signature__ = new_sig

        # Prepare docstring for schema generation
        description_text = (func.__doc__ or f'Endpoint for {func.__name__}').strip().replace("\n", " ")
        doc_parts = [
            f"summary: {func.__name__.replace('_', ' ').title()}",
            f"description: {description_text}"
        ]

        # Add path parameters to docstring if any
        if '{' in path and '}' in path:
            path_params = []
            import re
            for match in re.findall(r'\{(\w+)(?::\w+)?\}', path):
                path_params.append({
                    "name": match,
                    "in": "path",
                    "required": True,
                    "schema": {"type": "string"}
                })

            if path_params:
                doc_parts.append("parameters:")
                for param in path_params:
                    doc_parts.append(f"  - name: {param['name']}")
                    doc_parts.append(f"    in: path")
                    doc_parts.append(f"    required: true")
                    doc_parts.append(f"    schema:")
                    doc_parts.append(f"      type: string")

        # Determine actual body parameter for docstring
        path_param_names_for_doc = []
        import re
        for match in re.findall(r'\{(\w+)(?::\w+)?\}', path):
            path_param_names_for_doc.append(match)

        actual_body_param_name_for_doc = None
        actual_body_param_type_for_doc = None
        for name, param_type in param_types.items():
            if name not in path_param_names_for_doc:  # Not a path parameter
                actual_body_param_name_for_doc = name
                actual_body_param_type_for_doc = param_type
                break

        # Add request body schema if there's a body parameter
        if actual_body_param_name_for_doc and actual_body_param_type_for_doc and hasattr(actual_body_param_type_for_doc, '__annotations__'):
            body_schema = typed_dict_to_schema(actual_body_param_type_for_doc)
            doc_parts.append("requestBody:")
            doc_parts.append("  required: true")
            doc_parts.append("  content:")
            doc_parts.append("    application/json:")
            doc_parts.append("      schema:")
            # Format the schema properly in the docstring
            import yaml
            schema_yaml = yaml.dump(body_schema, default_flow_style=False)
            schema_lines = schema_yaml.split('\n')
            for line in schema_lines:
                if line.strip():
                    doc_parts.append(f"        {line}")

        # Add response schema based on return type
        if return_type:
            # Handle List[SomeType] return types
            if hasattr(return_type, '__origin__') and return_type.__origin__ is list:
                # This is a List[SomeType] return type
                inner_type = return_type.__args__[0] if return_type.__args__ else None
                if hasattr(inner_type, '__annotations__'):
                    inner_schema = typed_dict_to_schema(inner_type)
                    response_schema = {
                        "type": "array",
                        "items": inner_schema
                    }
                else:
                    response_schema = {"type": "array", "items": {}}
            elif hasattr(return_type, '__annotations__'):
                # This is a regular TypedDict return type
                response_schema = typed_dict_to_schema(return_type)
            else:
                # Generic fallback
                response_schema = {"type": "object"}
        else:
            # No return type annotation
            response_schema = {"type": "object"}

        doc_parts.append("responses:")
        doc_parts.append("  200:")
        doc_parts.append("    description: Success response")
        doc_parts.append("    content:")
        doc_parts.append("      application/json:")
        doc_parts.append("        schema:")
        # Format the response schema properly
        import yaml
        schema_yaml = yaml.dump(response_schema, default_flow_style=False)
        schema_lines = schema_yaml.split('\n')
        for line in schema_lines:
            if line.strip():
                doc_parts.append(f"          {line}")

        wrapper.__doc__ = '\n'.join(doc_parts)

        # Store metadata for route creation
        wrapper._endpoint_meta = {
            'method': method,
            'path': path,
            'func': wrapper
        }

        return wrapper

    return decorator


# TypedDict definitions for API endpoints
class PostCreate(TypedDict):
    title: str
    content: str
    author: Optional[str]


class PostUpdate(TypedDict):
    title: str
    content: str
    author: Optional[str]


class Post(TypedDict):
    id: int
    title: str
    content: str
    author: str
    created_at: str
    updated_at: str


class PostListResponse(TypedDict):
    posts: List[Post]


class PostResponse(TypedDict):
    post: Post


class DeleteResponse(TypedDict):
    message: str


class ErrorResponse(TypedDict):
    error: str


# JSON Schemas (for validation)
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

# Define schema components
def typed_dict_to_json_schema(typed_dict_type):
    """Convert a TypedDict to a JSON schema"""
    if not hasattr(typed_dict_type, '__annotations__'):
        return {}

    properties = {}
    required = []

    for field_name, field_type in typed_dict_type.__annotations__.items():
        # Handle basic types
        if field_type == str:
            field_schema = {"type": "string"}
            # Add specific constraints for certain field names
            if field_name == "title":
                field_schema.update({"minLength": 1, "maxLength": 255})
            elif field_name == "content":
                field_schema.update({"minLength": 1})
            elif field_name == "author":
                field_schema.update({"minLength": 1, "maxLength": 255})
        elif field_type == int:
            field_schema = {"type": "integer"}
        elif field_type == float:
            field_schema = {"type": "number"}
        elif field_type == bool:
            field_schema = {"type": "boolean"}
        elif hasattr(field_type, '__origin__') and field_type.__origin__ is list:
            # Handle List[T] - for simplicity, assuming List[Post] for now
            field_schema = {"type": "array", "items": {}}
        elif hasattr(field_type, '__args__') and len(field_type.__args__) > 0:
            # Handle Optional[T] and similar
            inner_type = field_type.__args__[0]
            if inner_type == str:
                field_schema = {"type": "string"}
                # Add specific constraints for certain field names
                if field_name == "title":
                    field_schema.update({"minLength": 1, "maxLength": 255})
                elif field_name == "content":
                    field_schema.update({"minLength": 1})
                elif field_name == "author":
                    field_schema.update({"minLength": 1, "maxLength": 255})
            elif inner_type == int:
                field_schema = {"type": "integer"}
            else:
                field_schema = {"type": "object", "properties": {}}
        else:
            # For complex types like Post, use object with properties
            if field_type == Post:
                field_schema = {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Unique identifier for the post"},
                        "title": {"type": "string", "description": "Title of the post", "minLength": 1, "maxLength": 255},
                        "content": {"type": "string", "description": "Content of the post", "minLength": 1},
                        "author": {"type": "string", "description": "Author of the post", "minLength": 1, "maxLength": 255},
                        "created_at": {"type": "string", "format": "date-time", "description": "Creation timestamp"},
                        "updated_at": {"type": "string", "format": "date-time", "description": "Last update timestamp"}
                    },
                    "required": ["id", "title", "content", "author", "created_at", "updated_at"]
                }
            else:
                field_schema = {"type": "object", "properties": {}}

        properties[field_name] = field_schema
        required.append(field_name)

    # Add additionalProperties constraint for PostCreate and PostUpdate
    result = {
        "type": "object",
        "properties": properties,
        "required": required
    }

    # Add additionalProperties: false for PostCreate and PostUpdate to match original schemas
    if typed_dict_type in [PostCreate, PostUpdate]:
        result["additionalProperties"] = False

    return result

COMPONENTS = {
    "schemas": {
        "PostCreate": typed_dict_to_json_schema(PostCreate),
        "PostUpdate": typed_dict_to_json_schema(PostUpdate),
        "Post": typed_dict_to_json_schema(Post),
        "PostListResponse": typed_dict_to_json_schema(PostListResponse),
        "PostResponse": typed_dict_to_json_schema(PostResponse),
        "DeleteResponse": typed_dict_to_json_schema(DeleteResponse),
        "ErrorResponse": typed_dict_to_json_schema(ErrorResponse),
        "Error": {
            "type": "object",
            "properties": {
                "error": {"type": "string", "description": "Error message"}
            },
            "required": ["error"]
        }
    }
}

# Configure SchemaGenerator
schema_generator = SchemaGenerator({
    "openapi": "3.0.0",
    "info": {
        "title": "edu-blog API",
        "description": "API for the edu-blog platform",
        "version": "1.0.0"
    },
    "components": COMPONENTS
})


@endpoint("GET", "/api/posts/")
async def list_posts() -> List[Post]:
    """
    Retrieve a list of all blog posts
    """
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

        return posts


async def get_post_by_id(post_id: int) -> Optional[Post]:
    """
    Helper function to retrieve a single blog post by ID
    """
    async with aiosqlite.connect('blog.db') as db:
        async with db.execute('SELECT * FROM posts WHERE id = ?', (post_id,)) as cursor:
            row = await cursor.fetchone()

        if row is None:
            return None

        post = {
            'id': row[0],
            'title': row[1],
            'content': row[2],
            'author': row[3],
            'created_at': row[4],
            'updated_at': row[5]
        }

        return post


@endpoint("GET", "/api/posts/{post_id:int}")
async def get_post(post_id: int) -> Post:
    """
    Retrieve a single blog post by ID
    """
    post = await get_post_by_id(post_id)
    if post is None:
        raise ValueError("Post not found")
    return post


@endpoint("POST", "/api/posts/")
async def create_post(post_data: PostCreate) -> Post:
    """
    Create a new blog post
    """
    title = post_data.get('title')
    content = post_data.get('content')
    author = post_data.get('author', 'Anonymous')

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

        created_post = {
            'id': row[0],
            'title': row[1],
            'content': row[2],
            'author': row[3],
            'created_at': row[4],
            'updated_at': row[5]
        }

        return created_post


@endpoint("PUT", "/api/posts/{post_id:int}")
async def update_post(post_id: int, post_data: PostUpdate) -> Post:
    """
    Update an existing blog post by ID
    """
    # Check if post exists first
    existing_post = await get_post_by_id(post_id)
    if existing_post is None:
        raise ValueError("Post not found")

    title = post_data.get('title')
    content = post_data.get('content')
    author = post_data.get('author')

    async with aiosqlite.connect('blog.db') as db:
        await db.execute(
            '''UPDATE posts SET title = ?, content = ?, author = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ?''',
            (title, content, author, post_id)
        )
        await db.commit()

        # Return the updated post
        updated_post = await get_post_by_id(post_id)
        return updated_post


@endpoint("DELETE", "/api/posts/{post_id:int}")
async def delete_post(post_id: int) -> DeleteResponse:
    """
    Delete a blog post by ID
    """
    # Check if post exists first
    existing_post = await get_post_by_id(post_id)
    if existing_post is None:
        raise ValueError("Post not found")

    async with aiosqlite.connect('blog.db') as db:
        await db.execute('DELETE FROM posts WHERE id = ?', (post_id,))
        await db.commit()

    return {'message': 'Post deleted successfully'}


# OpenAPI endpoint
async def openapi_json(request):
    # Generate schema on demand to ensure it's always up-to-date
    schema = schema_generator.get_schema(routes=app.routes)
    return JSONResponse(schema)


# Swagger UI endpoint
async def swagger_ui(request):
    swagger_html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>edu-blog API Documentation</title>
        <link rel="stylesheet" type="text/css" href="https://unpkg.com/swagger-ui-dist@latest/swagger-ui.css">
    </head>
    <body>
        <div id="swagger-ui"></div>
        <script src="https://unpkg.com/swagger-ui-dist@latest/swagger-ui-bundle.js"></script>
        <script>
            SwaggerUIBundle({
                url: '/openapi.json',
                dom_id: '#swagger-ui'
            });
        </script>
    </body>
    </html>
    """
    return HTMLResponse(swagger_html)


# Define routes - collect decorated endpoints
decorated_endpoints = [
    list_posts,
    get_post,
    create_post,
    update_post,
    delete_post
]

routes = []

# Add routes for decorated endpoints
for endpoint_func in decorated_endpoints:
    meta = getattr(endpoint_func, '_endpoint_meta', None)
    if meta:
        method = meta['method']
        path = meta['path']
        # Use the wrapped function from the metadata
        wrapped_func = meta['func']
        routes.append(Route(path, wrapped_func, methods=[method]))

# Add static routes
routes.extend([
    Route('/openapi.json', openapi_json, methods=['GET']),
    Route('/docs', swagger_ui, methods=['GET']),
    Mount('/', app=StaticFiles(directory='../frontend/public', html=True), name="static"),
])

# Add CORS middleware
middleware = [
    Middleware(CORSMiddleware,
               allow_origins=["*"],
               allow_credentials=True,
               allow_methods=["*"],
               allow_headers=["*"])
]

app = Starlette(routes=routes, middleware=middleware)

# Generate the schema after app creation
@app.on_event('startup')
async def startup_event():
    # Generate schema once on startup
    schema = schema_generator.get_schema(routes=app.routes)


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)
