"""Pydantic schemas for Transaction model."""
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.transaction import TransactionType
from app.schemas.product import ProductResponse
from app.schemas.warehouse import WarehouseResponse


class TransactionResponse(BaseModel):
    id: int
    product_id: int
    warehouse_id: int
    order_id: int | None
    user_id: int
    transaction_type: TransactionType
    quantity: int
    notes: str | None
    reference: str | None
    timestamp: datetime
    product: ProductResponse
    warehouse: WarehouseResponse

    model_config = {"from_attributes": True}


class TransactionListResponse(BaseModel):
    items: list[TransactionResponse]
    total: int
    page: int
    page_size: int
    pages: int
