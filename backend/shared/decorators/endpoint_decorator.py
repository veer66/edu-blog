from starlette.responses import JSONResponse
from typing import get_type_hints, get_origin, get_args, TypedDict
from jsonschema import validate
import inspect
import functools
import aiosqlite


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
                # First check if data is actually a dictionary-like object
                if not isinstance(data, dict):
                    raise ValidationError(f"Expected a dictionary-like object, got {type(data).__name__}")

                for field_name, field_type in typed_dict_type.__annotations__.items():
                    if field_name not in data:
                        # Check if field is required (not Optional)
                        if hasattr(field_type, '__origin__') and field_type.__origin__ is not type(None):
                            # This is a simplification - in real usage, Optional would be handled differently
                            if field_name in typed_dict_type.__annotations__:  # If it's in annotations, it's required unless Optional
                                raise ValidationError(f"Missing required field: {field_name}")
                        continue

                    value = data[field_name]

                    # Check if this is an Annotated type to extract constraints
                    is_annotated = hasattr(field_type, '__metadata__')
                    base_type = field_type
                    metadata = ()

                    if is_annotated:
                        base_type = field_type.__origin__ if hasattr(field_type, '__origin__') else field_type.__args__[0]
                        metadata = getattr(field_type, '__metadata__', ())

                    # Validate based on type annotation
                    if base_type == str or field_type == str:
                        if not isinstance(value, str):
                            raise ValidationError(f"Field {field_name} must be a string, got {type(value).__name__}")

                        # Check for constraints in metadata if it's an Annotated type
                        if is_annotated:
                            for meta_item in metadata:
                                # Handle dictionary format metadata
                                if isinstance(meta_item, dict):
                                    if "min_length" in meta_item:
                                        min_len = meta_item["min_length"]
                                        if len(value.strip()) < min_len:
                                            raise ValidationError(f"Field {field_name} must have at least {min_len} character(s) after trimming whitespace")
                                    if "max_length" in meta_item:
                                        max_len = meta_item["max_length"]
                                        if len(value) > max_len:
                                            raise ValidationError(f"Field {field_name} must not exceed {max_len} character(s)")
                                # Handle string format metadata (fallback)
                                elif isinstance(meta_item, str):
                                    if "min_length=" in str(meta_item):
                                        min_len = int(str(meta_item).split("=")[1])
                                        if len(value.strip()) < min_len:
                                            raise ValidationError(f"Field {field_name} must have at least {min_len} character(s) after trimming whitespace")
                                    if "max_length=" in str(meta_item):
                                        max_len = int(str(meta_item).split("=")[1])
                                        if len(value) > max_len:
                                            raise ValidationError(f"Field {field_name} must not exceed {max_len} character(s)")

                        # Also check for required string fields that cannot be empty (fallback for non-Annotated fields)
                        if field_name in ['title', 'content', 'author'] and not value.strip():
                            raise ValidationError(f"Field {field_name} cannot be empty")
                    elif base_type == int or field_type == int:
                        if not isinstance(value, int):
                            raise ValidationError(f"Field {field_name} must be an integer, got {type(value).__name__}")
                    elif base_type == float or field_type == float:
                        if not isinstance(value, (int, float)):  # floats can come as ints from JSON
                            raise ValidationError(f"Field {field_name} must be a number, got {type(value).__name__}")
                    elif base_type == bool or field_type == bool:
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

                        # Check if inner_type is Annotated
                        inner_is_annotated = hasattr(inner_type, '__metadata__')
                        inner_base_type = inner_type
                        inner_metadata = ()

                        if inner_is_annotated:
                            inner_base_type = inner_type.__origin__ if hasattr(inner_type, '__origin__') else inner_type.__args__[0]
                            inner_metadata = getattr(inner_type, '__metadata__', ())

                        if inner_base_type == str and not isinstance(value, str):
                            raise ValidationError(f"Field {field_name} must be a string, got {type(value).__name__}")
                        elif inner_base_type == str:
                            # Check for constraints in metadata if it's an Annotated type
                            if inner_is_annotated:
                                for meta_item in inner_metadata:
                                    # Handle dictionary format metadata
                                    if isinstance(meta_item, dict):
                                        if "min_length" in meta_item:
                                            min_len = meta_item["min_length"]
                                            if len(value.strip()) < min_len:
                                                raise ValidationError(f"Field {field_name} must have at least {min_len} character(s) after trimming whitespace")
                                        if "max_length" in meta_item:
                                            max_len = meta_item["max_length"]
                                            if len(value) > max_len:
                                                raise ValidationError(f"Field {field_name} must not exceed {max_len} character(s)")
                                    # Handle string format metadata (fallback)
                                    elif isinstance(meta_item, str):
                                        if "min_length=" in str(meta_item):
                                            min_len = int(str(meta_item).split("=")[1])
                                            if len(value.strip()) < min_len:
                                                raise ValidationError(f"Field {field_name} must have at least {min_len} character(s) after trimming whitespace")
                                        if "max_length=" in str(meta_item):
                                            max_len = int(str(meta_item).split("=")[1])
                                            if len(value) > max_len:
                                                raise ValidationError(f"Field {field_name} must not exceed {max_len} character(s)")

                            # Also check for required string fields that cannot be empty (fallback for non-Annotated fields)
                            if field_name in ['title', 'content', 'author'] and not value.strip():
                                raise ValidationError(f"Field {field_name} cannot be empty")
                        elif inner_base_type == int and not isinstance(value, int):
                            raise ValidationError(f"Field {field_name} must be an integer, got {type(value).__name__}")
                        elif inner_base_type == float and not isinstance(value, (int, float)):
                            raise ValidationError(f"Field {field_name} must be a number, got {type(value).__name__}")
                        elif inner_base_type == bool and not isinstance(value, bool):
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
                        try:
                            params[param_name] = int(request.path_params[param_name])
                        except ValueError:
                            return JSONResponse({'error': f'Invalid value for {param_name}: must be an integer'}, status_code=400)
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
            except aiosqlite.IntegrityError as e:
                # Handle database integrity errors (like NOT NULL constraint failures)
                if "NOT NULL constraint failed" in str(e):
                    return JSONResponse({'error': f'Database constraint violation: {str(e)}'}, status_code=400)
                else:
                    return JSONResponse({'error': f'Database error: {str(e)}'}, status_code=500)
            except Exception as e:
                # Handle other exceptions - check if it's a "not found" error
                error_msg = str(e)
                if "not found" in error_msg.lower():
                    return JSONResponse({'error': error_msg}, status_code=404)
                else:
                    return JSONResponse({'error': f'Server error: {error_msg}'}, status_code=500)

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
