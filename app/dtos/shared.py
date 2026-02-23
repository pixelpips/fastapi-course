from pydantic import BaseModel, Field


from typing import Generic, Optional, TypeVar

T = TypeVar("T")


class RequestParameters(BaseModel):
    pageNumber: int = Field(1, ge=1)
    pageSize: int = Field(10, ge=1, le=100)
    search: Optional[str] = Field(None, min_length=1, max_length=100)


class PageResponse(BaseModel, Generic[T]):
    pageNumber: int
    pageSize: int
    totalPages: int
    totalCount: int
    records: list[T]


class ApiResponse(BaseModel, Generic[T]):
    message: str
    isSuccessful: bool
    statusCode: int
    data: Optional[T] = None


class ApiPageResponse(BaseModel, Generic[T]):
    message: str
    isSuccessful: bool
    statusCode: int
    data: PageResponse[T]
