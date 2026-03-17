from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.services.appointment_service import AppointmentService
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentResponse,
    CancelRequest,
    RescheduleRequest,
)

router = APIRouter(prefix="/appointments", tags=["Appointments"])


@router.post("/", response_model=AppointmentResponse, status_code=201)
async def book_appointment(
    data: AppointmentCreate,
    db: AsyncSession = Depends(get_db),
):
    """Book a new appointment."""
    service = AppointmentService(db)
    try:
        appointment = await service.create_appointment(data)
        return appointment
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{booking_id}", response_model=AppointmentResponse)
async def get_appointment(
    booking_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Fetch an appointment by booking ID (e.g. APT-A3F9B2)."""
    service = AppointmentService(db)
    appointment = await service.get_appointment_by_booking_id(booking_id)

    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")

    return appointment


@router.patch("/{booking_id}/cancel", response_model=AppointmentResponse)
async def cancel_appointment(
    booking_id: str,
    data: CancelRequest,
    db: AsyncSession = Depends(get_db),
):
    """Cancel an existing appointment."""
    service = AppointmentService(db)
    try:
        appointment = await service.cancel_appointment(
            booking_id=booking_id,
            reason=data.reason
        )
        return appointment
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/{booking_id}/reschedule", response_model=AppointmentResponse)
async def reschedule_appointment(
    booking_id: str,
    data: RescheduleRequest,
    db: AsyncSession = Depends(get_db),
):
    """Reschedule an existing appointment to a new slot."""
    service = AppointmentService(db)
    try:
        appointment = await service.reschedule_appointment(
            booking_id=booking_id,
            new_slot_id=data.new_slot_id
        )
        return appointment
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))