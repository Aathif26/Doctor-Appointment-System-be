from langchain_core.tools import tool
from pydantic import BaseModel, Field, model_validator
from typing import Optional

class BookAppointmentInput(BaseModel):
    """
    Accepts BOTH snake_case and camelCase from LLM.
    model_validator merges them before tool executes.
    """
    doctor_id:  int  = Field(..., description="Doctor ID integer from search_doctors result")

    # Accept BOTH formats — whichever LLM sends will pass Groq validation
    slot_id:  Optional[int] = Field(None, description="Slot ID integer from get_available_slots result")
    slotId:   Optional[int] = Field(None, description="Slot ID integer from get_available_slots result")

    user_name:  str = Field(..., description="Patient full name string")
    user_phone: str = Field(..., description="Patient phone number, minimum 10 digits")
    notes: Optional[str] = Field(None, description="Optional notes")

    @model_validator(mode="after")
    def resolve_slot_id(self) -> "BookAppointmentInput":
        """
        If LLM sent 'slotId' → copy to 'slot_id'.
        Ensures slot_id is always populated regardless of which key LLM used.
        """
        if self.slot_id is None and self.slotId is not None:
            self.slot_id = self.slotId
        if self.slot_id is None:
            raise ValueError("slot_id (or slotId) is required")
        return self

class CancelAppointmentInput(BaseModel):
    booking_id: str = Field(..., description="Booking ID in format APT-XXXXXX")
    bookingId:  Optional[str] = Field(None, description="Booking ID in format APT-XXXXXX")
    reason: Optional[str] = Field(None, description="Reason for cancellation")

    @model_validator(mode="after")
    def resolve_booking_id(self) -> "CancelAppointmentInput":
        if not self.booking_id and self.bookingId:
            self.booking_id = self.bookingId
        if not self.booking_id:
            raise ValueError("booking_id is required")
        return self


class RescheduleAppointmentInput(BaseModel):
    booking_id: Optional[str] = Field(None, description="Existing booking ID APT-XXXXXX")
    bookingId: Optional[str] = Field(None, description="Existing booking ID APT-XXXXXX")
    new_slot_id: Optional[int] = Field(None, description="New slot ID integer from get_available_slots")
    newSlotId: Optional[int] = Field(None, description="New slot ID integer from get_available_slots")

    @model_validator(mode="after")
    def resolve_fields(self) -> "RescheduleAppointmentInput":
        if not self.booking_id and self.bookingId:
            self.booking_id = self.bookingId
        if not self.new_slot_id and self.newSlotId:
            self.new_slot_id = self.newSlotId
        if not self.booking_id:
            raise ValueError("booking_id is required")
        if not self.new_slot_id:
            raise ValueError("new_slot_id is required")
        return self

# book appointment
@tool(args_schema=BookAppointmentInput)
async def book_appointment(
    doctor_id: int,
    slot_id: int,
    user_name: str,
    user_phone: str,
    slotId: Optional[int] = None,
    notes: Optional[str] = None,
) -> str:
    """
    Book a doctor appointment for a patient.
    Call ONLY after confirming doctor_id and slot_id from tool results.
    """
    # Resolve slot_id from either format
    resolved_slot_id = slot_id or slotId
    if not resolved_slot_id:
        return "slot_id is required. Use get_available_slots to get valid slot IDs."

    from app.db.session import AsyncSessionLocal
    from app.services.appointment_service import AppointmentService
    from app.services.doctor_service import DoctorService
    from app.services.slot_service import SlotService
    from app.schemas.appointment import AppointmentCreate

    async with AsyncSessionLocal() as db:
        # Guard 1 — doctor exists
        doctor = await DoctorService(db).get_doctor_by_id(doctor_id)
        if not doctor:
            return (
                f"Doctor ID {doctor_id} not found. "
                f"Use search_doctors tool to get valid IDs."
            )

        # Guard 2 — slot exists and belongs to doctor
        slot = await SlotService(db).get_slot_by_id(resolved_slot_id)
        if not slot:
            return (
                f"Slot ID {resolved_slot_id} not found. "
                f"Use get_available_slots tool to get valid IDs."
            )
        if slot.doctor_id != doctor_id:
            return (
                f"Slot {resolved_slot_id} does not belong to Doctor {doctor_id}."
            )

        # Guard 3 — valid phone
        digits = user_phone.replace(" ", "").replace("-", "").replace("+", "")
        if not digits.isdigit() or len(digits) < 10:
            return "Invalid phone number. Provide a valid 10-digit phone number."

        try:
            service = AppointmentService(db)
            appointment = await service.create_appointment(
                AppointmentCreate(
                    doctor_id = doctor_id,
                    slot_id = resolved_slot_id,
                    user_name = user_name,
                    user_phone = user_phone,
                    notes = notes,
                )
            )
            await db.commit()

            return (
                f"Appointment booked!\n"
                f"Booking ID  : {appointment.booking_id}\n"
                f"Doctor      : {doctor.name} ({doctor.specialty})\n"
                f"Date & Time : {slot.date} "
                f"{slot.start_time.strftime('%I:%M %p')}\n"
                f"Patient     : {appointment.user_name}\n"
                f"Phone       : {appointment.user_phone}\n\n"
                f"Save Booking ID: {appointment.booking_id}"
            )
        except ValueError as e:
            return f"Booking failed: {str(e)}"

# cancel appointment
@tool(args_schema=CancelAppointmentInput)
async def cancel_appointment(
    booking_id: str,
    bookingId: Optional[str] = None,
    reason: Optional[str] = None,
) -> str:
    """Cancel an existing appointment using booking ID (format: APT-XXXXXX)."""
    resolved_id = booking_id or bookingId
    if not resolved_id:
        return "booking_id is required."

    from app.db.session import AsyncSessionLocal
    from app.services.appointment_service import AppointmentService

    async with AsyncSessionLocal() as db:
        try:
            appointment = await AppointmentService(db).cancel_appointment(
                booking_id=resolved_id,
                reason=reason
            )
            await db.commit()
            return (
                f"Appointment {resolved_id} cancelled.\n"
                f"The slot is now available for others."
            )
        except ValueError as e:
            return f"Cancellation failed: {str(e)}"

# reschedule appointment
@tool(args_schema=RescheduleAppointmentInput)
async def reschedule_appointment(
    booking_id: Optional[str] = None,
    new_slot_id: Optional[int] = None,
    bookingId: Optional[str] = None,
    newSlotId: Optional[int] = None,
) -> str:
    """Reschedule an appointment to a new slot."""
    resolved_booking_id = booking_id or bookingId
    resolved_slot_id    = new_slot_id or newSlotId

    if not resolved_booking_id:
        return "booking_id is required."
    if not resolved_slot_id:
        return "new_slot_id is required."

    from app.db.session import AsyncSessionLocal
    from app.services.appointment_service import AppointmentService

    async with AsyncSessionLocal() as db:
        try:
            appointment = await AppointmentService(db).reschedule_appointment(
                booking_id  = resolved_booking_id,
                new_slot_id = resolved_slot_id,
            )
            await db.commit()
            return (
                f"Appointment rescheduled!\n"
                f"Booking ID : {appointment.booking_id}\n"
                f"New Slot   : {resolved_slot_id}\n"
                f"Status     : {appointment.status.value}"
            )
        except ValueError as e:
            return f"Reschedule failed: {str(e)}"