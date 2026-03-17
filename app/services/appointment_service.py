from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional

from app.models.appointment import Appointment, AppointmentStatus
from app.models.slot import SlotStatus
from app.schemas.appointment import AppointmentCreate
from app.services.slot_service import SlotService


class AppointmentService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.slot_service = SlotService(db)  # composition pattern

    async def create_appointment(
        self,
        data: AppointmentCreate
    ) -> Appointment:
        """
        Book an appointment.
        Steps:
          1. Check slot is still available (race condition guard)
          2. Create appointment record
          3. Mark slot as BOOKED
        """
        # Step 1 — verify slot is available
        slot = await self.slot_service.get_slot_by_id(data.slot_id)

        if not slot:
            raise ValueError("Slot not found")

        if slot.status != SlotStatus.AVAILABLE:
            raise ValueError(
                f"Slot is no longer available. Current status: {slot.status.value}"
            )

        # Step 2 — create appointment
        appointment = Appointment(
            doctor_id  = data.doctor_id,
            slot_id    = data.slot_id,
            user_name  = data.user_name,
            user_phone = data.user_phone,
            notes      = data.notes,
            status     = AppointmentStatus.CONFIRMED,
        )
        self.db.add(appointment)
        await self.db.flush()   # get the appointment.id before committing

        # Step 3 — mark slot as booked
        await self.slot_service.mark_slot_booked(data.slot_id)

        return appointment

    async def get_appointment_by_booking_id(
        self,
        booking_id: str
    ) -> Optional[Appointment]:
        """Fetch appointment by the human-readable booking ID."""
        result = await self.db.execute(
            select(Appointment).where(Appointment.booking_id == booking_id)
        )
        return result.scalar_one_or_none()

    async def cancel_appointment(
        self,
        booking_id: str,
        reason: Optional[str] = None
    ) -> Appointment:
        """
        Cancel an appointment.
        Also frees up the slot so others can book it.
        """
        appointment = await self.get_appointment_by_booking_id(booking_id)

        if not appointment:
            raise ValueError(f"No appointment found with booking ID: {booking_id}")

        if appointment.status == AppointmentStatus.CANCELLED:
            raise ValueError("Appointment is already cancelled")

        if appointment.status == AppointmentStatus.COMPLETED:
            raise ValueError("Cannot cancel a completed appointment")

        # Update status
        appointment.status = AppointmentStatus.CANCELLED
        if reason:
            appointment.notes = f"Cancelled: {reason}"

        # Free up the slot
        await self.slot_service.mark_slot_available(appointment.slot_id)
        await self.db.flush()

        return appointment

    async def reschedule_appointment(
        self,
        booking_id: str,
        new_slot_id: int
    ) -> Appointment:
        """
        Reschedule to a new slot.
        Frees old slot, books new slot.
        """
        appointment = await self.get_appointment_by_booking_id(booking_id)

        if not appointment:
            raise ValueError(f"No appointment found with booking ID: {booking_id}")

        if appointment.status in [
            AppointmentStatus.CANCELLED,
            AppointmentStatus.COMPLETED
        ]:
            raise ValueError(
                f"Cannot reschedule a {appointment.status.value} appointment"
            )

        # Verify new slot is available
        new_slot = await self.slot_service.get_slot_by_id(new_slot_id)
        if not new_slot:
            raise ValueError("New slot not found")
        if new_slot.status != SlotStatus.AVAILABLE:
            raise ValueError("New slot is not available")

        # Free old slot → book new slot
        await self.slot_service.mark_slot_available(appointment.slot_id)
        await self.slot_service.mark_slot_booked(new_slot_id)

        # Update appointment
        old_slot_id          = appointment.slot_id
        appointment.slot_id  = new_slot_id
        appointment.status   = AppointmentStatus.RESCHEDULED
        appointment.notes    = f"Rescheduled from slot {old_slot_id} to {new_slot_id}"

        await self.db.flush()
        return appointment