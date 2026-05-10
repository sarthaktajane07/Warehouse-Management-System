"""Warehouse model."""
from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Warehouse(Base):
    __tablename__ = "warehouses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    location: Mapped[str] = mapped_column(String(512), nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    inventory_entries: Mapped[list["Inventory"]] = relationship("Inventory", back_populates="warehouse")  # type: ignore[name-defined] # noqa: F821
    orders: Mapped[list["Order"]] = relationship("Order", back_populates="warehouse")  # type: ignore[name-defined] # noqa: F821
    transactions: Mapped[list["Transaction"]] = relationship("Transaction", back_populates="warehouse")  # type: ignore[name-defined] # noqa: F821

    def __repr__(self) -> str:
        return f"<Warehouse id={self.id} name={self.name}>"
