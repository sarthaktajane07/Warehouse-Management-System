"""Inventory router — stock operations and queries."""
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.inventory import Inventory
from app.models.user import User
from app.schemas.inventory import (
    InventoryListResponse,
    InventoryResponse,
    LowStockResponse,
    StockInRequest,
    StockOutRequest,
    TransferRequest,
)
from app.services import inventory_service
from app.utils.auth import get_current_user, require_manager_or_above
from app.utils.pagination import PaginationParams, build_page_response, paginate

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/inventory", tags=["Inventory"])


@router.get("", response_model=InventoryListResponse)
def list_inventory(
    pagination: PaginationParams = Depends(paginate),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    """List all inventory records across all warehouses."""
    query = db.query(Inventory)
    total = query.count()
    items = query.offset(pagination.offset).limit(pagination.limit).all()
    return build_page_response(items, total, pagination)


@router.get("/low-stock", response_model=LowStockResponse)
def low_stock_alerts(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    """Return inventory entries that are at or below their low-stock threshold."""
    items = inventory_service.get_low_stock(db)
    return {"items": items, "total": len(items)}


@router.get("/{warehouse_id}", response_model=InventoryListResponse)
def inventory_by_warehouse(
    warehouse_id: int,
    pagination: PaginationParams = Depends(paginate),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    """Get all inventory records for a specific warehouse."""
    query = db.query(Inventory).filter(Inventory.warehouse_id == warehouse_id)
    total = query.count()
    items = query.offset(pagination.offset).limit(pagination.limit).all()
    return build_page_response(items, total, pagination)


@router.post("/stock-in", response_model=InventoryResponse, status_code=status.HTTP_200_OK)
def stock_in(
    request: StockInRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager_or_above),
) -> Inventory:
    """Add stock to a warehouse for a given product."""
    return inventory_service.stock_in(db, request, current_user)


@router.post("/stock-out", response_model=InventoryResponse, status_code=status.HTTP_200_OK)
def stock_out(
    request: StockOutRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager_or_above),
) -> Inventory:
    """Remove stock from a warehouse. Raises 400 if insufficient stock."""
    return inventory_service.stock_out(db, request, current_user)


@router.post("/transfer", response_model=dict, status_code=status.HTTP_200_OK)
def transfer(
    request: TransferRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager_or_above),
) -> dict:
    """Transfer stock between two warehouses."""
    result = inventory_service.transfer_stock(db, request, current_user)
    return {
        "message": "Transfer completed successfully",
        "source_quantity": result["source"].quantity,
        "destination_quantity": result["destination"].quantity,
    }
