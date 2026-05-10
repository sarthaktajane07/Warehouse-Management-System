"""Pydantic schemas for Inventory model."""
from pydantic import BaseModel, Field

from app.schemas.product import ProductResponse
from app.schemas.warehouse import WarehouseResponse


class InventoryBase(BaseModel):
    product_id: int = Field(..., gt=0)
    warehouse_id: int = Field(..., gt=0)
    low_stock_threshold: int = Field(default=10, ge=0)


class StockInRequest(BaseModel):
    product_id: int = Field(..., gt=0, examples=[1])
    warehouse_id: int = Field(..., gt=0, examples=[1])
    quantity: int = Field(..., gt=0, examples=[100])
    low_stock_threshold: int = Field(default=10, ge=0, examples=[10])
    notes: str | None = Field(None, max_length=500)


class StockOutRequest(BaseModel):
    product_id: int = Field(..., gt=0, examples=[1])
    warehouse_id: int = Field(..., gt=0, examples=[1])
    quantity: int = Field(..., gt=0, examples=[20])
    notes: str | None = Field(None, max_length=500)


class TransferRequest(BaseModel):
    product_id: int = Field(..., gt=0, examples=[1])
    from_warehouse_id: int = Field(..., gt=0, examples=[1])
    to_warehouse_id: int = Field(..., gt=0, examples=[2])
    quantity: int = Field(..., gt=0, examples=[50])
    notes: str | None = Field(None, max_length=500)


class InventoryResponse(BaseModel):
    id: int
    product_id: int
    warehouse_id: int
    quantity: int
    low_stock_threshold: int
    is_low_stock: bool
    product: ProductResponse
    warehouse: WarehouseResponse

    model_config = {"from_attributes": True}


class InventoryListResponse(BaseModel):
    items: list[InventoryResponse]
    total: int
    page: int
    page_size: int
    pages: int


class LowStockResponse(BaseModel):
    items: list[InventoryResponse]
    total: int
