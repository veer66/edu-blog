from starlette.schemas import SchemaGenerator
from typing import Dict, List, Optional, get_type_hints, get_origin, get_args, TypedDict
import json
from jsonschema import validate
import inspect
import functools
# Define ValidationError for our custom validation
class ValidationError(Exception):
    pass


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
            if hasattr(field_type, '__annotations__'):
                # Recursively convert nested TypedDict
                field_schema = typed_dict_to_json_schema(field_type)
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
    # We'll check by name since we can't compare directly to the classes here
    if hasattr(typed_dict_type, '__name__') and typed_dict_type.__name__ in ['PostCreate', 'PostUpdate', 'CommentCreate', 'CommentUpdate']:
        result["additionalProperties"] = False
    
    return result


# Define the TypedDict classes here for schema generation
class PostCreate(TypedDict):
    title: str
    content: str
    author: Optional[str]


class PostUpdate(TypedDict):
    title: str
    content: str
    author: str


class Post(TypedDict):
    id: int
    title: str
    content: str
    author: str
    created_at: str
    updated_at: str


class CommentCreate(TypedDict):
    post_id: int
    content: str
    author: Optional[str]


class CommentUpdate(TypedDict):
    content: str
    author: Optional[str]


class Comment(TypedDict):
    id: int
    post_id: int
    content: str
    author: str
    created_at: str
    updated_at: str


# Define schema components
COMPONENTS = {
    "schemas": {
        # Posts schemas
        "PostCreate": typed_dict_to_json_schema(PostCreate),
        "PostUpdate": typed_dict_to_json_schema(PostUpdate),
        "Post": typed_dict_to_json_schema(Post),
        
        # Comments schemas
        "CommentCreate": typed_dict_to_json_schema(CommentCreate),
        "CommentUpdate": typed_dict_to_json_schema(CommentUpdate),
        "Comment": typed_dict_to_json_schema(Comment),
        
        # Common response schemas
        "DeleteResponse": {
            "type": "object",
            "properties": {
                "message": {"type": "string", "description": "Success message"}
            },
            "required": ["message"]
        },
        "ErrorResponse": {
            "type": "object",
            "properties": {
                "error": {"type": "string", "description": "Error message"}
            },
            "required": ["error"]
        },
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