# Schemathesis API Tests

This project includes comprehensive API tests using Schemathesis, a property-based testing tool for API testing that validates your API against its OpenAPI schema.

## Setup

Make sure you have the required dependencies installed:

```bash
pip install -r requirements.txt
pip install schemathesis
```

## Running Tests

To run all Schemathesis tests:

```bash
python -m pytest test_api_schemathesis.py
```

To run specific tests:

```bash
# Run only schema validation tests
python -m pytest test_api_schemathesis.py::test_schema_generation

# Run only API conformance tests
python -m pytest test_api_schemathesis.py -k "conformance"

# Run with verbose output
python -m pytest test_api_schemathesis.py -v
```

## Test Coverage

The test suite includes:

1. **Schema Validation Tests**: Verify that the generated OpenAPI schema is valid and contains expected paths and components
2. **API Conformance Tests**: Use Schemathesis to generate test cases from the schema and verify API compliance
3. **Functional Tests**: Test individual endpoint functionality
4. **Component Tests**: Verify that schema components (TypedDict conversions) are properly defined

## Key Features

- **Property-Based Testing**: Schemathesis automatically generates test cases based on your API schema
- **Schema Compliance**: Ensures your API matches its OpenAPI specification
- **Type Safety**: Validates that the TypedDict-based endpoint definitions work correctly
- **Decorator Validation**: Tests that the `@endpoint` decorator properly annotates functions

## Architecture

The tests validate the custom `@endpoint` decorator that allows defining API endpoints with type annotations:

```python
@endpoint("POST", "/api/posts/")
async def create_post(post_data: PostCreate) -> Post:
    # Implementation here
    pass
```

This decorator automatically:
- Extracts type information from parameters and return types
- Generates appropriate OpenAPI schema documentation
- Creates proper request/response handling
- Integrates with Starlette's routing system