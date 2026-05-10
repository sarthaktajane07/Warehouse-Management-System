"""Pagination helpers for list endpoints."""
import math

from fastapi import Query
from pydantic import BaseModel

from app.config import settings


class PaginationParams(BaseModel):
    page: int = 1
    page_size: int = settings.DEFAULT_PAGE_SIZE

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


def paginate(page: int = Query(1, ge=1, description="Page number"),
             page_size: int = Query(
                 settings.DEFAULT_PAGE_SIZE,
                 ge=1,
                 le=settings.MAX_PAGE_SIZE,
                 description="Items per page",
             )) -> PaginationParams:
    """FastAPI dependency to extract pagination parameters."""
    return PaginationParams(page=page, page_size=page_size)


def build_page_response(items: list, total: int, pagination: PaginationParams) -> dict:
    """Build a standardized paginated response dictionary."""
    pages = math.ceil(total / pagination.page_size) if total > 0 else 1
    return {
        "items": items,
        "total": total,
        "page": pagination.page,
        "page_size": pagination.page_size,
        "pages": pages,
    }
