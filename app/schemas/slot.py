from pydantic import BaseModel
from datetime import date, time
from typing import Optional
from app.models.slot import SlotStatus


class SlotResponse(BaseModel):
    id: int
    doctor_id: int
    date: date
    start_time: time
    end_time: time
    status: SlotStatus

    class Config:
        from_attributes = True