"""Reports router — aggregated data endpoints."""
import logging
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.inventory import InventoryListResponse, LowStockResponse
from app.schemas.transaction import TransactionListResponse
from app.services import report_service
from app.utils.auth import get_current_user
from app.utils.pagination import PaginationParams, build_page_response, paginate

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("/stock-summary", response_model=InventoryListResponse)
def stock_summary(
    pagination: PaginationParams = Depends(paginate),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    """Current stock levels across all products and warehouses."""
    all_items = report_service.get_stock_summary(db)
    total = len(all_items)
    start = pagination.offset
    end = start + pagination.limit
    return build_page_response(all_items[start:end], total, pagination)


@router.get("/low-stock", response_model=LowStockResponse)
def low_stock_report(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    """Products that have fallen below their low-stock threshold."""
    items = report_service.get_low_stock_report(db)
    return {"items": items, "total": len(items)}


@router.get("/transactions", response_model=TransactionListResponse)
def transaction_history(
    start_date: datetime | None = Query(None, description="ISO 8601 start date filter"),
    end_date: datetime | None = Query(None, description="ISO 8601 end date filter"),
    product_id: int | None = Query(None, description="Filter by product ID"),
    warehouse_id: int | None = Query(None, description="Filter by warehouse ID"),
    pagination: PaginationParams = Depends(paginate),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    """Paginated transaction history with optional date and product/warehouse filters."""
    items, total = report_service.get_transaction_history(
        db,
        start_date=start_date,
        end_date=end_date,
        product_id=product_id,
        warehouse_id=warehouse_id,
        page=pagination.page,
        page_size=pagination.page_size,
    )
    return build_page_response(items, total, pagination)


@router.get("/orders-summary")
def orders_summary(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    """Order counts grouped by status."""
    return report_service.get_orders_summary(db)
