import enum
import uuid
from sqlalchemy import Column, Integer, String, Date, ForeignKey, Enum, Text
from sqlalchemy.orm import relationship
from app.db.base import Base


class AppointmentStatus(str, enum.Enum):
    PENDING     = "pending"
    CONFIRMED   = "confirmed"
    CANCELLED   = "cancelled"
    RESCHEDULED = "rescheduled"
    COMPLETED   = "completed"


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)

    # Human-readable booking ID (e.g. APT-A3F9B2)
    booking_id = Column(
        String(20),
        unique=True,
        nullable=False,
        default=lambda: f"APT-{uuid.uuid4().hex[:6].upper()}"
    )

    # Foreign Keys
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=False)
    slot_id = Column(Integer, ForeignKey("slots.id"), nullable=False, unique=True)

    # User info (no auth system yet — just name + phone)
    user_name = Column(String(100), nullable=False)
    user_phone = Column(String(20), nullable=False)

    status = Column(
        Enum(AppointmentStatus),
        default=AppointmentStatus.CONFIRMED,
        nullable=False
    )
    notes = Column(Text, nullable=True)   # optional notes from user

    # Relationships
    doctor = relationship("Doctor", back_populates="appointments")
    slot = relationship("Slot", back_populates="appointment")

    def __repr__(self):
        return f"<Appointment {self.booking_id} - {self.user_name} [{self.status}]>"