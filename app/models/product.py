"""Product model."""
from decimal import Decimal

from sqlalchemy import Boolean, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    sku: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    unit: Mapped[str] = mapped_column(String(50), nullable=False, default="pcs")
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    inventory_entries: Mapped[list["Inventory"]] = relationship("Inventory", back_populates="product")  # type: ignore[name-defined] # noqa: F821
    order_items: Mapped[list["OrderItem"]] = relationship("OrderItem", back_populates="product")  # type: ignore[name-defined] # noqa: F821
    transactions: Mapped[list["Transaction"]] = relationship("Transaction", back_populates="product")  # type: ignore[name-defined] # noqa: F821

    def __repr__(self) -> str:
        return f"<Product id={self.id} sku={self.sku} name={self.name}>"
