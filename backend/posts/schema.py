from typing import TypedDict, Annotated, List

class PostCreate(TypedDict):
    title: Annotated[str, {"min_length": 1}]
    content: str
    author: str | None


class PostUpdate(TypedDict):
    title: str
    content: str
    author: str | None


class Post(TypedDict):
    id: int
    title: Annotated[str, {"min_length": 1}]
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