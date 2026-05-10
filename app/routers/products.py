"""Products router — CRUD for products."""
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.product import Product
from app.models.user import User
from app.schemas.product import ProductCreate, ProductListResponse, ProductResponse, ProductUpdate
from app.utils.auth import get_current_user, require_manager_or_above
from app.utils.pagination import PaginationParams, build_page_response, paginate

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/products", tags=["Products"])


@router.get("", response_model=ProductListResponse)
def list_products(
    search: str | None = Query(None, description="Search by name or SKU"),
    category: str | None = Query(None, description="Filter by category"),
    is_active: bool = Query(True, description="Filter by active status"),
    pagination: PaginationParams = Depends(paginate),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    """List all products with optional search and category filter."""
    query = db.query(Product).filter(Product.is_active == is_active)
    if search:
        like = f"%{search}%"
        query = query.filter(
            (Product.name.ilike(like)) | (Product.sku.ilike(like))
        )
    if category:
        query = query.filter(Product.category.ilike(f"%{category}%"))

    total = query.count()
    items = query.order_by(Product.id).offset(pagination.offset).limit(pagination.limit).all()
    return build_page_response(items, total, pagination)


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    product_data: ProductCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager_or_above),
) -> Product:
    """Create a new product. Requires Manager or Admin role."""
    if db.query(Product).filter(Product.sku == product_data.sku).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"SKU '{product_data.sku}' is already in use",
        )
    product = Product(**product_data.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    logger.info("PRODUCT_CREATED | id=%s sku=%s user=%s", product.id, product.sku, current_user.email)
    return product


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Product:
    """Get a single product by ID."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product


@router.put("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    updates: ProductUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager_or_above),
) -> Product:
    """Update a product. Requires Manager or Admin role."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    update_data = updates.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)
    logger.info("PRODUCT_UPDATED | id=%s user=%s", product_id, current_user.email)
    return product


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager_or_above),
) -> None:
    """Soft-delete a product (sets is_active=False). Requires Manager or Admin role."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    product.is_active = False
    db.commit()
    logger.info("PRODUCT_DELETED | id=%s user=%s", product_id, current_user.email)
