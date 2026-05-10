"""Inventory service — core business logic for all stock operations."""
import logging

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.models.inventory import Inventory
from app.models.product import Product
from app.models.transaction import Transaction, TransactionType
from app.models.user import User
from app.models.warehouse import Warehouse
from app.schemas.inventory import StockInRequest, StockOutRequest, TransferRequest

logger = logging.getLogger(__name__)


def _get_active_product(db: Session, product_id: int) -> Product:
    product = db.query(Product).filter(Product.id == product_id, Product.is_active == True).first()  # noqa: E712
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} not found or deactivated",
        )
    return product


def _get_active_warehouse(db: Session, warehouse_id: int) -> Warehouse:
    warehouse = db.query(Warehouse).filter(
        Warehouse.id == warehouse_id, Warehouse.is_active == True  # noqa: E712
    ).first()
    if not warehouse:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Warehouse with id {warehouse_id} not found or deactivated",
        )
    return warehouse


def _get_or_create_inventory(db: Session, product_id: int, warehouse_id: int,
                              low_stock_threshold: int = 10) -> Inventory:
    """Get existing inventory record or create one."""
    inv = db.query(Inventory).filter(
        Inventory.product_id == product_id,
        Inventory.warehouse_id == warehouse_id,
    ).first()
    if not inv:
        inv = Inventory(
            product_id=product_id,
            warehouse_id=warehouse_id,
            quantity=0,
            low_stock_threshold=low_stock_threshold,
        )
        db.add(inv)
        db.flush()
    return inv


def stock_in(db: Session, request: StockInRequest, current_user: User) -> Inventory:
    """Add stock to a warehouse for a given product."""
    _get_active_product(db, request.product_id)
    _get_active_warehouse(db, request.warehouse_id)

    inv = _get_or_create_inventory(
        db, request.product_id, request.warehouse_id, request.low_stock_threshold
    )
    inv.quantity += request.quantity

    txn = Transaction(
        product_id=request.product_id,
        warehouse_id=request.warehouse_id,
        user_id=current_user.id,
        transaction_type=TransactionType.STOCK_IN,
        quantity=request.quantity,
        notes=request.notes,
    )
    db.add(txn)
    db.commit()
    db.refresh(inv)

    logger.info(
        "STOCK_IN | product_id=%s warehouse_id=%s qty=%s user=%s",
        request.product_id, request.warehouse_id, request.quantity, current_user.email,
    )
    return inv


def stock_out(db: Session, request: StockOutRequest, current_user: User) -> Inventory:
    """Remove stock from a warehouse for a given product."""
    _get_active_product(db, request.product_id)
    _get_active_warehouse(db, request.warehouse_id)

    inv = db.query(Inventory).filter(
        Inventory.product_id == request.product_id,
        Inventory.warehouse_id == request.warehouse_id,
    ).first()
    if not inv or inv.quantity < request.quantity:
        available = inv.quantity if inv else 0
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient stock. Available: {available}, Requested: {request.quantity}",
        )

    inv.quantity -= request.quantity

    txn = Transaction(
        product_id=request.product_id,
        warehouse_id=request.warehouse_id,
        user_id=current_user.id,
        transaction_type=TransactionType.STOCK_OUT,
        quantity=-request.quantity,
        notes=request.notes,
    )
    db.add(txn)
    db.commit()
    db.refresh(inv)

    logger.info(
        "STOCK_OUT | product_id=%s warehouse_id=%s qty=%s user=%s",
        request.product_id, request.warehouse_id, request.quantity, current_user.email,
    )
    return inv


def transfer_stock(db: Session, request: TransferRequest, current_user: User) -> dict:
    """Transfer stock between two warehouses."""
    if request.from_warehouse_id == request.to_warehouse_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Source and destination warehouses must be different",
        )

    _get_active_product(db, request.product_id)
    _get_active_warehouse(db, request.from_warehouse_id)
    _get_active_warehouse(db, request.to_warehouse_id)

    source_inv = db.query(Inventory).filter(
        Inventory.product_id == request.product_id,
        Inventory.warehouse_id == request.from_warehouse_id,
    ).first()

    if not source_inv or source_inv.quantity < request.quantity:
        available = source_inv.quantity if source_inv else 0
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient stock in source warehouse. Available: {available}, Requested: {request.quantity}",
        )

    dest_inv = _get_or_create_inventory(db, request.product_id, request.to_warehouse_id)

    source_inv.quantity -= request.quantity
    dest_inv.quantity += request.quantity

    # Log both legs of the transfer
    txn_out = Transaction(
        product_id=request.product_id,
        warehouse_id=request.from_warehouse_id,
        user_id=current_user.id,
        transaction_type=TransactionType.TRANSFER_OUT,
        quantity=-request.quantity,
        notes=request.notes,
        reference=f"TRANSFER_TO_{request.to_warehouse_id}",
    )
    txn_in = Transaction(
        product_id=request.product_id,
        warehouse_id=request.to_warehouse_id,
        user_id=current_user.id,
        transaction_type=TransactionType.TRANSFER_IN,
        quantity=request.quantity,
        notes=request.notes,
        reference=f"TRANSFER_FROM_{request.from_warehouse_id}",
    )
    db.add_all([txn_out, txn_in])
    db.commit()
    db.refresh(source_inv)
    db.refresh(dest_inv)

    logger.info(
        "TRANSFER | product_id=%s from=%s to=%s qty=%s user=%s",
        request.product_id, request.from_warehouse_id, request.to_warehouse_id,
        request.quantity, current_user.email,
    )
    return {"source": source_inv, "destination": dest_inv}


def get_low_stock(db: Session) -> list[Inventory]:
    """Return all inventory entries where quantity <= low_stock_threshold."""
    return (
        db.query(Inventory)
        .filter(Inventory.quantity <= Inventory.low_stock_threshold)
        .all()
    )
