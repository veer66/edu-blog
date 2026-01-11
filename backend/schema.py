from starlette.schemas import SchemaGenerator
from typing import Dict, get_type_hints, get_origin, get_args, TypedDict, Annotated
import json
from jsonschema import validate
import inspect
import functools
from posts.dto import PostCreate, PostUpdate, Post, PostListResponse, PostResponse
from comments.dto import CommentCreate, CommentUpdate, Comment, CommentListResponse, CommentResponse
from users.dto import UserCreate, UserUpdate, User, Token, LoginRequest, RefreshTokenRequest, LogoutRequest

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
        # Handle Annotated types to extract metadata
        if hasattr(field_type, '__metadata__'):
            # This is an Annotated type, extract the base type and metadata
            base_type = field_type.__origin__ if hasattr(field_type, '__origin__') else field_type.__args__[0]
            metadata = getattr(field_type, '__metadata__', ())

            # Process metadata to extract constraints
            field_schema = {}
            if base_type == str:
                field_schema = {"type": "string"}
                for meta_item in metadata:
                    # Handle dictionary format metadata
                    if isinstance(meta_item, dict):
                        if "min_length" in meta_item:
                            field_schema.update({"minLength": meta_item["min_length"]})
                        if "max_length" in meta_item:
                            field_schema.update({"maxLength": meta_item["max_length"]})
                    # Handle string format metadata (fallback)
                    elif isinstance(meta_item, str):
                        if "min_length=" in meta_item:
                            min_len = int(meta_item.split("=")[1])
                            field_schema.update({"minLength": min_len})
                        if "max_length=" in meta_item:
                            max_len = int(meta_item.split("=")[1])
                            field_schema.update({"maxLength": max_len})
            elif base_type == int:
                field_schema = {"type": "integer"}
            elif base_type == float:
                field_schema = {"type": "number"}
            elif base_type == bool:
                field_schema = {"type": "boolean"}
            else:
                field_schema = {"type": "string"}  # default fallback
        else:
            # Handle basic types (non-Annotated)
            if field_type == str:
                field_schema = {"type": "string"}
                # Add specific constraints for certain field names (fallback for non-Annotated fields)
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
            elif hasattr(field_type, '__origin__') and field_type.__origin__ is type(None):
                # Handle Optional[T] where T is Annotated
                field_schema = {"type": ["string", "null"]}  # For Optional[str]
            elif hasattr(field_type, '__args__') and len(field_type.__args__) > 0:
                # Handle Optional[T] and similar
                inner_type = field_type.__args__[0]

                # Check if inner_type is Annotated
                inner_is_annotated = hasattr(inner_type, '__metadata__')
                inner_base_type = inner_type
                inner_metadata = ()

                if inner_is_annotated:
                    inner_base_type = inner_type.__origin__ if hasattr(inner_type, '__origin__') else inner_type.__args__[0]
                    inner_metadata = getattr(inner_type, '__metadata__', ())

                if inner_base_type == str:
                    field_schema = {"type": "string"}
                    # Check for constraints in metadata if it's an Annotated type
                    if inner_is_annotated:
                        for meta_item in inner_metadata:
                            # Handle dictionary format metadata
                            if isinstance(meta_item, dict):
                                if "min_length" in meta_item:
                                    field_schema.update({"minLength": meta_item["min_length"]})
                                if "max_length" in meta_item:
                                    field_schema.update({"maxLength": meta_item["max_length"]})
                            # Handle string format metadata (fallback)
                            elif isinstance(meta_item, str):
                                if "min_length=" in meta_item:
                                    min_len = int(meta_item.split("=")[1])
                                    field_schema.update({"minLength": min_len})
                                if "max_length=" in meta_item:
                                    max_len = int(meta_item.split("=")[1])
                                    field_schema.update({"maxLength": max_len})
                    # Add specific constraints for certain field names (fallback for non-Annotated fields)
                    elif field_name == "title":
                        field_schema.update({"minLength": 1, "maxLength": 255})
                    elif field_name == "content":
                        field_schema.update({"minLength": 1})
                    elif field_name == "author":
                        field_schema.update({"minLength": 1, "maxLength": 255})
                elif inner_base_type == int:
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

        # Users schemas
        "UserCreate": typed_dict_to_json_schema(UserCreate),
        "UserUpdate": typed_dict_to_json_schema(UserUpdate),
        "User": typed_dict_to_json_schema(User),
        "Token": typed_dict_to_json_schema(Token),
        "LoginRequest": typed_dict_to_json_schema(LoginRequest),
        "RefreshTokenRequest": typed_dict_to_json_schema(RefreshTokenRequest),
        "LogoutRequest": typed_dict_to_json_schema(LogoutRequest),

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