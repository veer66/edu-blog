import contextvars

# Context variable to store the database path
db_path_var: contextvars.ContextVar[str] = contextvars.ContextVar('db_path', default="blog.db")