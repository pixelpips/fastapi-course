from datetime import datetime

from pydantic import BaseModel


class PostRequest(BaseModel):
    title: str
    content: str
    published:  bool


class CreatePostRequest(PostRequest):
    pass


class PostResponse(PostRequest):
    id: int
    created_at: datetime
