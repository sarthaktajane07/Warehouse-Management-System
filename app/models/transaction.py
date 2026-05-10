"""Transaction model - audit ledger for inventory changes."""
import enum
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class TransactionType(str, enum.Enum):
    STOCK_IN = "STOCK_IN"
    STOCK_OUT = "STOCK_OUT"
    TRANSFER_IN = "TRANSFER_IN"
    TRANSFER_OUT = "TRANSFER_OUT"
    ORDER_IN = "ORDER_IN"
    ORDER_OUT = "ORDER_OUT"
    ADJUSTMENT = "ADJUSTMENT"


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    warehouse_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("warehouses.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    order_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("orders.id", ondelete="SET NULL"), nullable=True, index=True
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    transaction_type: Mapped[TransactionType] = mapped_column(Enum(TransactionType), nullable=False, index=True)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)  # positive = in, negative = out
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reference: Mapped[str | None] = mapped_column(String(100), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )

    # Relationships
    product: Mapped["Product"] = relationship("Product", back_populates="transactions")  # type: ignore[name-defined] # noqa: F821
    warehouse: Mapped["Warehouse"] = relationship("Warehouse", back_populates="transactions")  # type: ignore[name-defined] # noqa: F821
    order: Mapped["Order | None"] = relationship("Order", back_populates="transactions")  # type: ignore[name-defined] # noqa: F821
    user: Mapped["User"] = relationship("User", back_populates="transactions")  # type: ignore[name-defined] # noqa: F821

    def __repr__(self) -> str:
        return f"<Transaction id={self.id} type={self.transaction_type} qty={self.quantity}>"
