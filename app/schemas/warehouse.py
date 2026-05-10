"""Pydantic schemas for Warehouse model."""
from pydantic import BaseModel, Field, field_validator


class WarehouseBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, examples=["Warehouse Alpha"])
    location: str = Field(..., min_length=1, max_length=512, examples=["123 Industrial Park, Chicago, IL"])
    capacity: int = Field(..., ge=0, examples=[5000])
    description: str | None = Field(None, max_length=2000)

    @field_validator("name", "location")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        return v.strip()


class WarehouseCreate(WarehouseBase):
    pass


class WarehouseUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    location: str | None = Field(None, min_length=1, max_length=512)
    capacity: int | None = Field(None, ge=0)
    description: str | None = None
    is_active: bool | None = None


class WarehouseResponse(WarehouseBase):
    id: int
    is_active: bool

    model_config = {"from_attributes": True}


class WarehouseListResponse(BaseModel):
    items: list[WarehouseResponse]
    total: int
    page: int
    page_size: int
    pages: int
