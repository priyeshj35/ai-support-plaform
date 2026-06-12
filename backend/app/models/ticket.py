from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.enums import TicketCategory, TicketPriority, TicketStatus


def enum_values(enum_class: type[TicketStatus] | type[TicketPriority] | type[TicketCategory]) -> list[str]:
    return [item.value for item in enum_class]


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[TicketStatus] = mapped_column(
        Enum(TicketStatus, values_callable=enum_values),
        default=TicketStatus.OPEN,
        nullable=False,
        index=True,
    )
    priority: Mapped[TicketPriority] = mapped_column(
        Enum(TicketPriority, values_callable=enum_values),
        default=TicketPriority.MEDIUM,
        nullable=False,
        index=True,
    )
    category: Mapped[TicketCategory] = mapped_column(
        Enum(TicketCategory, values_callable=enum_values),
        default=TicketCategory.GENERAL,
        nullable=False,
        index=True,
    )
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    assigned_to: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    customer = relationship("User", back_populates="customer_tickets", foreign_keys=[customer_id])
    agent = relationship("User", back_populates="assigned_tickets", foreign_keys=[assigned_to])
    messages = relationship("Message", back_populates="ticket", cascade="all, delete-orphan")
    ai_logs = relationship("AILog", back_populates="ticket", cascade="all, delete-orphan")
