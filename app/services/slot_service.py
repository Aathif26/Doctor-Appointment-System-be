from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import date
from typing import Optional
from app.models.slot import Slot, SlotStatus


class SlotService:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_available_slots(
        self,
        doctor_id: int,
        date: Optional[date] = None
    ) -> list[Slot]:
        """
        Get all AVAILABLE slots for a doctor.
        Optionally filter by date.
        """
        query = (
            select(Slot)
            .where(
                Slot.doctor_id == doctor_id,
                Slot.status == SlotStatus.AVAILABLE
            )
            .order_by(Slot.date, Slot.start_time)  # sorted chronologically
        )

        if date:
            query = query.where(Slot.date == date)

        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_slot_by_id(self, slot_id: int) -> Optional[Slot]:
        """Fetch a single slot."""
        result = await self.db.execute(
            select(Slot).where(Slot.id == slot_id)
        )
        return result.scalar_one_or_none()

    async def mark_slot_booked(self, slot_id: int) -> None:
        """Mark a slot as BOOKED after appointment is created."""
        slot = await self.get_slot_by_id(slot_id)
        if slot:
            slot.status = SlotStatus.BOOKED
            await self.db.flush()   # persist within current transaction

    async def mark_slot_available(self, slot_id: int) -> None:
        """Mark a slot back to AVAILABLE (used during cancellation)."""
        slot = await self.get_slot_by_id(slot_id)
        if slot:
            slot.status = SlotStatus.AVAILABLE
            await self.db.flush()

    async def get_slot_by_id_and_doctor(
        self,
        slot_id: int,
        doctor_id: int
    ) -> Optional[Slot]:
        """
        Fetch slot only if it belongs to the given doctor.
        Prevents cross-doctor slot assignment.
        """
        result = await self.db.execute(
            select(Slot).where(
                Slot.id == slot_id,
                Slot.doctor_id == doctor_id,
                Slot.status == SlotStatus.AVAILABLE
            )
        )
        return result.scalar_one_or_none()