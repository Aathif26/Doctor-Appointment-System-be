from pydantic import BaseModel
from typing import Optional


class DoctorBase(BaseModel):
    name: str
    specialty: str
    phone: str
    email: str
    bio: Optional[str] = None


class DoctorCreate(DoctorBase):
    """Used when creating a new doctor — API receives this"""
    pass


class DoctorResponse(DoctorBase):
    """Used when returning doctor data — API sends this"""
    id: int
    is_active: bool

    class Config:
        from_attributes = True