"""Order service — business logic for order lifecycle."""
import logging
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.inventory import Inventory
from app.models.order import Order, OrderItem, OrderStatus, OrderType
from app.models.transaction import Transaction, TransactionType
from app.models.user import User
from app.schemas.order import OrderCreate, OrderStatusUpdate

logger = logging.getLogger(__name__)


def _generate_reference(order_type: OrderType) -> str:
    prefix = "PO" if order_type == OrderType.IN else "SO"
    unique_part = uuid.uuid4().hex[:8].upper()
    return f"{prefix}-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{unique_part}"


def create_order(db: Session, order_data: OrderCreate, current_user: User) -> Order:
    """Create a new order with line items."""
    from app.models.product import Product
    from app.models.warehouse import Warehouse

    warehouse = db.query(Warehouse).filter(
        Warehouse.id == order_data.warehouse_id, Warehouse.is_active == True  # noqa: E712
    ).first()
    if not warehouse:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Warehouse not found or deactivated")

    # Validate all products exist
    for item in order_data.items:
        product = db.query(Product).filter(
            Product.id == item.product_id, Product.is_active == True  # noqa: E712
        ).first()
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product id {item.product_id} not found or deactivated",
            )

    reference = order_data.reference_number or _generate_reference(order_data.order_type)

    # Check reference uniqueness
    if db.query(Order).filter(Order.reference_number == reference).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Reference number '{reference}' already exists",
        )

    order = Order(
        order_type=order_data.order_type,
        status=OrderStatus.PENDING,
        created_by=current_user.id,
        warehouse_id=order_data.warehouse_id,
        notes=order_data.notes,
        reference_number=reference,
    )
    db.add(order)
    db.flush()

    for item_data in order_data.items:
        item = OrderItem(
            order_id=order.id,
            product_id=item_data.product_id,
            quantity=item_data.quantity,
            unit_price=item_data.unit_price,
        )
        db.add(item)

    db.commit()
    db.refresh(order)
    logger.info("ORDER_CREATED | id=%s type=%s ref=%s user=%s", order.id, order.order_type, reference, current_user.email)
    return order


def update_order_status(
    db: Session, order_id: int, status_update: OrderStatusUpdate, current_user: User
) -> Order:
    """Update an order's status, applying inventory changes on COMPLETED."""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")

    old_status = order.status
    new_status = status_update.status

    # Validate state transitions
    valid_transitions: dict[OrderStatus, list[OrderStatus]] = {
        OrderStatus.PENDING: [OrderStatus.PROCESSING, OrderStatus.CANCELLED],
        OrderStatus.PROCESSING: [OrderStatus.COMPLETED, OrderStatus.CANCELLED],
        OrderStatus.COMPLETED: [],
        OrderStatus.CANCELLED: [],
    }
    if new_status not in valid_transitions[old_status]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot transition from {old_status} to {new_status}",
        )

    if new_status == OrderStatus.COMPLETED:
        _apply_inventory_changes(db, order, current_user)

    order.status = new_status
    if status_update.notes:
        order.notes = (order.notes or "") + f"\n[{new_status}] {status_update.notes}"
    order.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(order)
    logger.info("ORDER_STATUS | id=%s %s -> %s user=%s", order.id, old_status, new_status, current_user.email)
    return order


def _apply_inventory_changes(db: Session, order: Order, current_user: User) -> None:
    """Apply inventory adjustments when an order is marked COMPLETED."""
    for item in order.items:
        inv = db.query(Inventory).filter(
            Inventory.product_id == item.product_id,
            Inventory.warehouse_id == order.warehouse_id,
        ).first()

        if order.order_type == OrderType.OUT:
            # Stock-out: verify sufficient stock
            if not inv or inv.quantity < item.quantity:
                available = inv.quantity if inv else 0
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Insufficient stock for product id {item.product_id}. "
                        f"Available: {available}, Required: {item.quantity}"
                    ),
                )
            inv.quantity -= item.quantity
            txn_type = TransactionType.ORDER_OUT
            qty_delta = -item.quantity
        else:
            # Stock-in: create inventory record if needed
            if not inv:
                inv = Inventory(
                    product_id=item.product_id,
                    warehouse_id=order.warehouse_id,
                    quantity=0,
                    low_stock_threshold=10,
                )
                db.add(inv)
                db.flush()
            inv.quantity += item.quantity
            txn_type = TransactionType.ORDER_IN
            qty_delta = item.quantity

        txn = Transaction(
            product_id=item.product_id,
            warehouse_id=order.warehouse_id,
            order_id=order.id,
            user_id=current_user.id,
            transaction_type=txn_type,
            quantity=qty_delta,
            notes=f"Order {order.reference_number} completed",
            reference=order.reference_number,
        )
        db.add(txn)


def delete_order(db: Session, order_id: int) -> None:
    """Soft-cancel or hard delete a PENDING order."""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    if order.status not in (OrderStatus.PENDING, OrderStatus.CANCELLED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PENDING or CANCELLED orders can be deleted",
        )
    db.delete(order)
    db.commit()
