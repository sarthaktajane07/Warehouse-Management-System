"""Pydantic schemas for Order and OrderItem models."""
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.models.order import OrderStatus, OrderType
from app.schemas.product import ProductResponse


class OrderItemCreate(BaseModel):
    product_id: int = Field(..., gt=0, examples=[1])
    quantity: int = Field(..., gt=0, examples=[10])
    unit_price: Decimal = Field(..., ge=Decimal("0.00"), examples=[9.99])


class OrderItemResponse(BaseModel):
    id: int
    order_id: int
    product_id: int
    quantity: int
    unit_price: Decimal
    subtotal: Decimal
    product: ProductResponse

    model_config = {"from_attributes": True}


class OrderCreate(BaseModel):
    order_type: OrderType = Field(..., examples=[OrderType.IN])
    warehouse_id: int = Field(..., gt=0, examples=[1])
    notes: str | None = Field(None, max_length=1000)
    reference_number: str | None = Field(None, max_length=100, examples=["PO-2024-001"])
    items: list[OrderItemCreate] = Field(..., min_length=1)

    @field_validator("items")
    @classmethod
    def items_not_empty(cls, v: list[OrderItemCreate]) -> list[OrderItemCreate]:
        if len(v) == 0:
            raise ValueError("Order must have at least one item")
        return v


class OrderStatusUpdate(BaseModel):
    status: OrderStatus = Field(..., examples=[OrderStatus.PROCESSING])
    notes: str | None = Field(None, max_length=1000)


class OrderResponse(BaseModel):
    id: int
    order_type: OrderType
    status: OrderStatus
    created_by: int
    warehouse_id: int
    notes: str | None
    reference_number: str | None
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemResponse]

    model_config = {"from_attributes": True}


class OrderListResponse(BaseModel):
    items: list[OrderResponse]
    total: int
    page: int
    page_size: int
    pages: int
