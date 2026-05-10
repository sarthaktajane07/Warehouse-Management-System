"""Orders router — full order lifecycle management."""
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.order import Order, OrderStatus, OrderType
from app.models.user import User
from app.schemas.order import OrderCreate, OrderListResponse, OrderResponse, OrderStatusUpdate
from app.services import order_service
from app.utils.auth import get_current_user, require_manager_or_above
from app.utils.pagination import PaginationParams, build_page_response, paginate

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/orders", tags=["Orders"])


@router.get("", response_model=OrderListResponse)
def list_orders(
    order_type: OrderType | None = Query(None, description="Filter by IN or OUT"),
    order_status: OrderStatus | None = Query(None, alias="status", description="Filter by status"),
    warehouse_id: int | None = Query(None, description="Filter by warehouse"),
    pagination: PaginationParams = Depends(paginate),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    """List orders with optional filters."""
    query = db.query(Order)
    if order_type:
        query = query.filter(Order.order_type == order_type)
    if order_status:
        query = query.filter(Order.status == order_status)
    if warehouse_id:
        query = query.filter(Order.warehouse_id == warehouse_id)

    total = query.count()
    items = (
        query.order_by(Order.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
        .all()
    )
    return build_page_response(items, total, pagination)


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(
    order_data: OrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Order:
    """Create a new order with line items."""
    return order_service.create_order(db, order_data, current_user)


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Order:
    """Get a single order by ID."""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


@router.put("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: int,
    status_update: OrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager_or_above),
) -> Order:
    """Update an order's status. Inventory is updated automatically on COMPLETED."""
    return order_service.update_order_status(db, order_id, status_update, current_user)


@router.delete("/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager_or_above),
) -> None:
    """Delete a PENDING or CANCELLED order."""
    order_service.delete_order(db, order_id)
    logger.info("ORDER_DELETED | id=%s user=%s", order_id, current_user.email)
