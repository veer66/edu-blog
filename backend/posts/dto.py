from typing import TypedDict, Annotated, List

class PostCreate(TypedDict):
    title: Annotated[str, {"min_length": 1}]
    content: Annotated[str, {"min_length": 1}]
    author: Annotated[str, {"min_length": 1}] | None


class PostUpdate(TypedDict):
    title: Annotated[str, {"min_length": 1}]
    content: Annotated[str, {"min_length": 1}]
    author: Annotated[str, {"min_length": 1}] | None


class Post(TypedDict):
    id: int
    title: Annotated[str, {"min_length": 1}]
    content: Annotated[str, {"min_length": 1}]
    author: Annotated[str, {"min_length": 1}]
    created_at: str
    updated_at: str


class PostListResponse(TypedDict):
    posts: List[Post]


class PostResponse(TypedDict):
    post: Post


class DeleteResponse(TypedDict):
    message: Annotated[str, {"min_length": 1}]


class ErrorResponse(TypedDict):
    error: Annotated[str, {"min_length": 1}]