from pydantic import BaseModel
from typing import Optional
from app.models.appointment import AppointmentStatus


class AppointmentCreate(BaseModel):
    """What the API RECEIVES to book an appointment"""
    doctor_id: int
    slot_id: int
    user_name: str
    user_phone: str
    notes: Optional[str] = None

class AppointmentResponse(BaseModel):
    """What the API SENDS BACK after booking"""
    id: int
    booking_id: str
    doctor_id: int
    slot_id: int
    user_name: str
    user_phone: str
    status: AppointmentStatus
    notes: Optional[str] = None

    class Config:
        from_attributes = True


class CancelRequest(BaseModel):
    """Used for cancellation"""
    booking_id: str
    reason: Optional[str] = None


class RescheduleRequest(BaseModel):
    """Used for rescheduling"""
    booking_id: str
    new_slot_id: int


# ── Chat Schema 
class ChatMessage(BaseModel):
    """What the chat API receives"""
    message: str
    session_id: Optional[str] = None
    language: Optional[str] = None


class ChatResponse(BaseModel):
    """What the chat API sends back"""
    reply: str
    session_id: str
    intent: Optional[str] = None
    detected_language: Optional[str] = None
    language_name: Optional[str] = None