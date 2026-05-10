"""Pydantic schemas for Product model."""
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, field_validator

PositiveDecimal = Annotated[Decimal, Field(ge=Decimal("0.00"))]


class ProductBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, examples=["Widget A"])
    sku: str = Field(..., min_length=1, max_length=100, examples=["WGT-001"])
    category: str = Field(..., min_length=1, max_length=100, examples=["Electronics"])
    unit: str = Field(default="pcs", max_length=50, examples=["pcs"])
    price: Decimal = Field(..., ge=Decimal("0.00"), examples=[9.99])
    description: str | None = Field(None, max_length=2000)

    @field_validator("sku")
    @classmethod
    def sku_uppercase(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("name", "category")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        return v.strip()


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    category: str | None = Field(None, min_length=1, max_length=100)
    unit: str | None = Field(None, max_length=50)
    price: Decimal | None = Field(None, ge=Decimal("0.00"))
    description: str | None = None
    is_active: bool | None = None


class ProductResponse(ProductBase):
    id: int
    is_active: bool

    model_config = {"from_attributes": True}


class ProductListResponse(BaseModel):
    items: list[ProductResponse]
    total: int
    page: int
    page_size: int
    pages: int
