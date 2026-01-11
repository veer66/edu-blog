from typing import TypedDict, List

class CommentCreate(TypedDict):
    post_id: int
    content: str
    author: str | None


class CommentUpdate(TypedDict):
    content: str
    author: str | None


class Comment(TypedDict):
    id: int
    post_id: int
    content: str
    author: str
    created_at: str
    updated_at: str


class CommentListResponse(TypedDict):
    comments: List[Comment]


class CommentResponse(TypedDict):
    comment: Comment


class DeleteResponse(TypedDict):
    message: str


class ErrorResponse(TypedDict):
    error: str