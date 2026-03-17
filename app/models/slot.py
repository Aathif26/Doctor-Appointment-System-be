import enum
from sqlalchemy import Column, Integer, Date, Time, ForeignKey, Enum
from sqlalchemy.orm import relationship
from app.db.base import Base


class SlotStatus(str, enum.Enum):
    AVAILABLE = "available"
    BOOKED    = "booked"
    BLOCKED   = "blocked"    # doctor blocked this slot manually


class Slot(Base):
    __tablename__ = "slots"

    id = Column(Integer, primary_key=True, index=True)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    status = Column(Enum(SlotStatus), default=SlotStatus.AVAILABLE, nullable=False)

    # Relationships
    doctor = relationship("Doctor", back_populates="slots")
    appointment = relationship("Appointment", back_populates="slot", uselist=False)

    def __repr__(self):
        return f"<Slot {self.date} {self.start_time}-{self.end_time} [{self.status}]>"