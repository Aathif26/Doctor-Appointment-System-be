from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.db.session import get_db
from app.services.doctor_service import DoctorService
from app.schemas.doctor import DoctorResponse

from app.services.slot_service import SlotService
from app.schemas.slot import SlotResponse
from datetime import date

router = APIRouter(prefix="/doctors", tags=["Doctors"])

@router.get("/", response_model=list[DoctorResponse])
async def list_doctors(
    specialty: Optional[str] = Query(None, description="Filter by specialty"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get all doctors. Optionally filter by specialty.

    Examples:
    - GET /doctors
    - GET /doctors?specialty=cardiology
    - GET /doctors?specialty=neuro
    """
    service = DoctorService(db)
    doctors = await service.get_all_doctors(specialty=specialty)

    if not doctors:
        raise HTTPException(status_code=404, detail="No doctors found")
    
    return doctors

@router.get("/{doctor_id}", response_model=DoctorResponse)
async def get_doctor(
    doctor_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get a single doctor by ID"""
    service = DoctorService(db)
    doctor = await service.get_doctor_by_id(doctor_id)

    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    
    return doctor

@router.get("/{doctor_id}/slots", response_model=list[SlotResponse])
async def get_doctor_slots(
    doctor_id: int,
    date: Optional[date] = Query(None, description="Filter by date (YYYY-MM-DD)"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get available slots for a doctor.

    Examples:
    - GET /doctors/1/slots
    - GET /doctors/1/slots?date=2025-03-15
    """

    doctor_service = DoctorService(db)
    doctor = await doctor_service.get_doctor_by_id(doctor_id)

    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    
    slot_service = SlotService(db)
    slots = await slot_service.get_available_slots(doctor_id=doctor_id, date=date)

    if not slots:
        raise HTTPException(
            status_code=404,
            detail="No available slots for this doctor"
        )
    
    return slots