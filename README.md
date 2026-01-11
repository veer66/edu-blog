# edu-blog

An educational blog platform built with:
- Backend: Python + Starlette + SQLite + Hypothesis
- Frontend: ClojureScript + Bulma CSS

## Objective

This project serves as a learning exercise to explore several architectural concepts:

1. **Vertical Slice Architecture**: Organizing code by feature rather than by technical layer, grouping related functionality together (DTOs, repositories, endpoints) in feature-specific modules.

2. **Native Python Features**: Using built-in Python features like TypedDict and ContextVar instead of external libraries like Pydantic BaseModel and dependency injection frameworks.

3. **Native SQL and Migration Tool**: Using raw SQL with Sqitch for database migrations instead of an ORM, allowing for more direct control over database operations.

4. **Generative Testing**: Property-based testing using Hypothesis and API testing with Schemathesis based on OpenAPI schema to validate API behavior and catch edge cases.

5. **Agentic AI Assessment**: Evaluating the capabilities of agentic AI systems, particularly Qwen-code, in generating complex, well-architected applications with proper separation of concerns and adherence to best practices.

## Technology Stack

### Backend
- `main.py`: Main application with API endpoints
- `test_blog.py`: Property-based tests using Hypothesis
- Database: SQLite for simplicity

### Frontend
- `src/blog/core.cljs`: Main ClojureScript application using UIx
- `public/index.html`: Main HTML entry point
- `public/style.css`: Styling for the blog

## Notes

- **ClojureScript Choice**: This project uses ClojureScript for the frontend because I'm familiar with it, although CLJS+Python is not a common pairing.

## Setup Instructions

### Backend Setup
1. Navigate to the backend directory:
```bash
cd edu-blog/backend
```

2. Create a virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\\Scripts\\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Run tests:
```bash
python test_blog.py
```

5. Start the server:
```bash
python -m uvicorn main:app --reload
```

The backend will be available at `http://localhost:8000`

### Frontend Setup
1. Navigate to the frontend directory:
```bash
cd edu-blog/frontend
```

2. Install Clojure (requires Java 8+):
```bash
# On Linux/macOS:
curl -O https://download.clojure.org/install/linux-install-1.11.1.1189.sh
chmod +x linux-install-1.11.1.1189.sh
sudo ./linux-install-1.11.1.1189.sh

# On Windows:
# Download and run the installer from https://clojure.org/guides/install_clojure
```

3. Install shadow-cljs globally:
```bash
npm install -g shadow-cljs
```

4. Build the frontend:
```bash
shadow-cljs watch app  # For development
# or
shadow-cljs release app  # For production
```

## API Endpoints

- `GET /api/posts/` - Get all blog posts
- `POST /api/posts/` - Create a new blog post
- `GET /api/posts/{id}` - Get a specific blog post
- `PUT /api/posts/{id}` - Update a blog post
- `DELETE /api/posts/{id}` - Delete a blog post

## Features

- Full CRUD operations for blog posts
- Property-based testing with Hypothesis
- Responsive UI with ClojureScript and UIx
- SQLite database for persistence
- RESTful API design

## Testing

The backend includes both traditional unit tests and property-based tests using Hypothesis. Property-based tests automatically generate test cases to validate that the system behaves correctly under various inputs.

To run the comprehensive API tests:
```bash
./test.sh
```

This script starts the server and runs Schemathesis tests against the API to validate compliance with the OpenAPI specification and to check for various edge cases and potential vulnerabilities.

## Database Migrations

The application uses Sqitch for database migrations. To install Sqitch:

```bash
# On Ubuntu/Debian:
sudo apt-get install sqitch

# On macOS with Homebrew:
brew install sqitch

# On Windows with Chocolatey:
choco install sqitch
```

After installing Sqitch, you can manage the database schema:

```bash
# Navigate to the backend directory
cd edu-blog/backend

# Deploy the database schema
sqitch deploy

# Revert the database schema
sqitch revert

# Verify the database schema
sqitch verify

# Add a new change (example)
sqitch add new_feature -n "Add new feature to the database"
```

## API Documentation

The API includes OpenAPI documentation with JSON Schema validation:

- **OpenAPI Schema**: Available at `/openapi.json`
- **Swagger UI**: Available at `/docs`

### JSON Schema Validation

The API endpoints include JSON Schema validation for request bodies:

- **POST /api/posts/**: Validates that the request body contains:
  - `title`: String, minimum length 1, maximum length 255
  - `content`: String, minimum length 1
  - `author`: String, minimum length 1, maximum length 255 (optional, defaults to "Anonymous")

- **PUT /api/posts/{id}**: Validates that the request body contains:
  - `title`: String, minimum length 1, maximum length 255
  - `content`: String, minimum length 1
  - `author`: String, minimum length 1, maximum length 255

All endpoints return appropriate error messages when validation fails.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Development

The application follows a clean separation between frontend and backend. The frontend communicates with the backend via HTTP requests to the API endpoints.

For development, run the backend server and use shadow-cljs in watch mode to automatically rebuild the frontend when changes are made.