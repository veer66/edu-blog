from typing import TypedDict, Annotated, List

class CommentCreate(TypedDict):
    post_id: int
    content: Annotated[str, {"min_length": 1}]
    author: Annotated[str, {"min_length": 1}] | None


class CommentUpdate(TypedDict):
    content: Annotated[str, {"min_length": 1}]
    author: Annotated[str, {"min_length": 1}] | None


class Comment(TypedDict):
    id: int
    post_id: int
    content: Annotated[str, {"min_length": 1}]
    author: Annotated[str, {"min_length": 1}]
    created_at: str
    updated_at: str


class CommentListResponse(TypedDict):
    comments: List[Comment]


class CommentResponse(TypedDict):
    comment: Comment


class DeleteResponse(TypedDict):
    message: Annotated[str, {"min_length": 1}]


class ErrorResponse(TypedDict):
    error: Annotated[str, {"min_length": 1}]