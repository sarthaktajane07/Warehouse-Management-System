"""Warehouses router — CRUD for warehouses."""
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.warehouse import Warehouse
from app.schemas.warehouse import WarehouseCreate, WarehouseListResponse, WarehouseResponse, WarehouseUpdate
from app.utils.auth import get_current_user, require_admin, require_manager_or_above
from app.utils.pagination import PaginationParams, build_page_response, paginate

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/warehouses", tags=["Warehouses"])


@router.get("", response_model=WarehouseListResponse)
def list_warehouses(
    pagination: PaginationParams = Depends(paginate),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    """List all warehouses."""
    query = db.query(Warehouse).filter(Warehouse.is_active == True)  # noqa: E712
    total = query.count()
    items = query.order_by(Warehouse.id).offset(pagination.offset).limit(pagination.limit).all()
    return build_page_response(items, total, pagination)


@router.post("", response_model=WarehouseResponse, status_code=status.HTTP_201_CREATED)
def create_warehouse(
    warehouse_data: WarehouseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager_or_above),
) -> Warehouse:
    """Create a new warehouse. Requires Manager or Admin role."""
    if db.query(Warehouse).filter(Warehouse.name == warehouse_data.name).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Warehouse named '{warehouse_data.name}' already exists",
        )
    warehouse = Warehouse(**warehouse_data.model_dump())
    db.add(warehouse)
    db.commit()
    db.refresh(warehouse)
    logger.info("WAREHOUSE_CREATED | id=%s name=%s user=%s", warehouse.id, warehouse.name, current_user.email)
    return warehouse


@router.get("/{warehouse_id}", response_model=WarehouseResponse)
def get_warehouse(
    warehouse_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Warehouse:
    """Get a single warehouse by ID."""
    warehouse = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
    if not warehouse:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Warehouse not found")
    return warehouse


@router.put("/{warehouse_id}", response_model=WarehouseResponse)
def update_warehouse(
    warehouse_id: int,
    updates: WarehouseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager_or_above),
) -> Warehouse:
    """Update a warehouse. Requires Manager or Admin role."""
    warehouse = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
    if not warehouse:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Warehouse not found")

    update_data = updates.model_dump(exclude_unset=True)
    if "name" in update_data:
        conflict = db.query(Warehouse).filter(
            Warehouse.name == update_data["name"],
            Warehouse.id != warehouse_id,
        ).first()
        if conflict:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Warehouse name already in use")

    for field, value in update_data.items():
        setattr(warehouse, field, value)

    db.commit()
    db.refresh(warehouse)
    logger.info("WAREHOUSE_UPDATED | id=%s user=%s", warehouse_id, current_user.email)
    return warehouse


@router.delete("/{warehouse_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_warehouse(
    warehouse_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> None:
    """Soft-delete a warehouse. Requires Admin role."""
    warehouse = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
    if not warehouse:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Warehouse not found")
    warehouse.is_active = False
    db.commit()
    logger.info("WAREHOUSE_DELETED | id=%s user=%s", warehouse_id, current_user.email)
