"""Report service — aggregated data for dashboard endpoints."""
import logging
from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.inventory import Inventory
from app.models.order import Order, OrderStatus
from app.models.transaction import Transaction

logger = logging.getLogger(__name__)


def get_stock_summary(db: Session) -> list[dict]:
    """Return current stock levels for all product-warehouse combinations."""
    entries = (
        db.query(Inventory)
        .join(Inventory.product)
        .join(Inventory.warehouse)
        .all()
    )
    return entries


def get_low_stock_report(db: Session) -> list[dict]:
    """Return all inventory entries that are at or below their low-stock threshold."""
    return (
        db.query(Inventory)
        .filter(Inventory.quantity <= Inventory.low_stock_threshold)
        .join(Inventory.product)
        .join(Inventory.warehouse)
        .all()
    )


def get_transaction_history(
    db: Session,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    product_id: int | None = None,
    warehouse_id: int | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Transaction], int]:
    """Return paginated transaction history with optional date/product/warehouse filters."""
    query = db.query(Transaction)

    if start_date:
        query = query.filter(Transaction.timestamp >= start_date)
    if end_date:
        query = query.filter(Transaction.timestamp <= end_date)
    if product_id:
        query = query.filter(Transaction.product_id == product_id)
    if warehouse_id:
        query = query.filter(Transaction.warehouse_id == warehouse_id)

    total = query.count()
    items = (
        query.order_by(Transaction.timestamp.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total


def get_orders_summary(db: Session) -> dict:
    """Return order counts grouped by status."""
    rows = (
        db.query(Order.status, func.count(Order.id).label("count"))
        .group_by(Order.status)
        .all()
    )
    summary = {status.value: 0 for status in OrderStatus}
    for row in rows:
        summary[row.status.value] = row.count
    total = sum(summary.values())
    return {"by_status": summary, "total": total}
