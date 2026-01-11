#!/usr/bin/env python3

import inspect
import functools
from typing import get_type_hints


def endpoint(method: str, path: str):
    """
    Simplified decorator to debug the issue.
    """
    def decorator(func):
        print(f"Original function: {func.__name__}, signature: {inspect.signature(func)}")
        
        # Get type hints for the function
        try:
            type_hints = get_type_hints(func)
        except Exception:
            type_hints = {}
        
        print(f"Type hints: {type_hints}")
        
        # Create a wrapper function that handles the request/response
        async def wrapper(request):
            print("Wrapper function called with request")
            # This is where we'd extract parameters from the request
            # and call the original function
            return await func()  # Simplified for testing

        # Manually set the signature to show it takes a request parameter
        sig = inspect.signature(wrapper)
        # Create a new signature with just the request parameter
        new_params = [inspect.Parameter('request', inspect.Parameter.POSITIONAL_OR_KEYWORD)]
        new_sig = sig.replace(parameters=new_params)
        wrapper.__signature__ = new_sig

        print(f"Wrapper function signature: {inspect.signature(wrapper)}")

        # Store metadata for route creation
        wrapper._endpoint_meta = {
            'method': method,
            'path': path,
            'func': wrapper
        }

        print(f"Returning wrapper: {wrapper.__name__}, signature: {inspect.signature(wrapper)}")
        return wrapper
    
    return decorator


@endpoint('POST', '/test/')
async def test_func(param: str) -> str:
    """Test function."""
    return param


print(f"Final function: {test_func.__name__}")
print(f"Final signature: {inspect.signature(test_func)}")
print(f"Has _endpoint_meta: {hasattr(test_func, '_endpoint_meta')}")

if hasattr(test_func, '_endpoint_meta'):
    meta = test_func._endpoint_meta
    print(f"Meta func is same as test_func: {meta['func'] is test_func}")
    print(f"Meta func signature: {inspect.signature(meta['func'])}")
    
    params = list(inspect.signature(test_func).parameters.keys())
    print(f"Parameters: {params}")
    print(f"Has request parameter: {'request' in params}")