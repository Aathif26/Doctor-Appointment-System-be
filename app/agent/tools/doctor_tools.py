from langchain_core.tools import tool
from typing import Optional
from pydantic import BaseModel, Field

class SearchDoctorsInput(BaseModel):
    specialty: str = Field(
        ...,
        description=(
            "Medical specialty to search. "
            "Examples: 'cardiology', 'neurology', 'orthopedics', "
            "'dermatology', 'pediatrics'. "
            "Map user words: heart→cardiology, brain→neurology, "
            "bones→orthopedics, skin→dermatology, child→pediatrics"
        )
    )

class GetAvailableSlotsInput(BaseModel):
    doctor_id: int = Field(
        ...,
        description="Doctor's ID integer from search_doctors result."
    )
    date: Optional[str] = Field(
        None,
        description="Date in YYYY-MM-DD format. Calculate from 'tomorrow', 'next Monday' etc."
    )

@tool(args_schema=SearchDoctorsInput)
async def search_doctors(specialty: str) -> str:
    """
    Search for available doctors by their medical specialty.
    
    Use this tool when user mentions ANY of these:
    - A type of doctor: "cardiologist", "heart doctor", "neurologist"
    - A body part: "heart", "brain", "bones", "skin", "children"
    - A condition: "heart problem", "back pain", "skin issue"

    Args:
        specialty: Medical specialty to search for.
                   Examples: "cardiology", "neurology", "orthopedics",
                   "dermatology", "pediatrics"
                   Map user words → specialty:
                   "heart doctor" → "cardiology"
                   "brain doctor" → "neurology"  
                   "bone doctor"  → "orthopedics"
                   "skin doctor"  → "dermatology"
                   "child doctor" → "pediatrics"

    Returns:
        Numbered list of doctors with their IDs
    """
    from app.db.session import AsyncSessionLocal
    from app.services.doctor_service import DoctorService

    # Normalize input — handle common misspellings & variations
    specialty_clean = specialty.strip().lower()

    # Common word → specialty mapping (catches LLM variations)
    specialty_map = {
        "cardio": "cardiology",
        "cardiology": "cardiology",
        "heart": "cardiology",
        "neuro": "neurology",
        "neurology": "neurology",
        "brain": "neurology",
        "ortho": "orthopedics",
        "orthopedics": "orthopedics",
        "orthopedic": "orthopedics",
        "bone": "orthopedics",
        "derm": "dermatology",
        "dermatology": "dermatology",
        "skin": "dermatology",
        "pediatric": "pediatrics",
        "pediatrics": "pediatrics",
        "child": "pediatrics",
        "children": "pediatrics",
    }

    # Try to map to known specialty, fallback to raw input
    mapped_specialty = specialty_map.get(specialty_clean, specialty_clean)

    async with AsyncSessionLocal() as db:
        service = DoctorService(db)
        doctors = await service.get_all_doctors(specialty=mapped_specialty)

        if not doctors:
            return (
                f"No doctors found for '{specialty}'.\n"
                f"Available specialties: Cardiology, Neurology, "
                f"Orthopedics, Dermatology, Pediatrics"
            )
        
        result = f"Found {len(doctors)} doctor(s) for {mapped_specialty}:\n\n"
        for i, doc in enumerate(doctors, 1):
            result += (
                f"{i}. {doc.name}\n"
                f"   Specialty : {doc.specialty}\n"
                f"   Doctor ID : {doc.id}\n\n"
            )
        result += "Please choose a doctor by name or number."
        
        return result
    
@tool(args_schema=GetAvailableSlotsInput)
async def get_available_slots(doctor_id: int, date: Optional[str] = None) -> str:
    """
    Get available appointment slots for a specific doctor.

    Args:
        doctor_id: The doctor's ID number
        date: Optional date in YYYY-MM-DD format

    Returns:
        List of available time slots with their IDs
    """
    from app.db.session import AsyncSessionLocal
    from app.services.slot_service import SlotService
    import datetime

    async with AsyncSessionLocal() as db:
        service = SlotService(db)

        parsed_date = None
        if date:
            try:
                parsed_date = datetime.date.fromisoformat(date)
            except ValueError:
                return f"Invalid date format: {date}. Use YYYY-MM-DD"

        slots = await service.get_available_slots(
            doctor_id=doctor_id,
            date=parsed_date
        )

        if not slots:
            return f"No available slots for doctor ID {doctor_id}"

        result = f"Available slots for Doctor ID {doctor_id}:\n"
        for slot in slots:
            result += (
                f"  • SlotID:{slot.id} | "
                f"{slot.date} | "
                f"{slot.start_time.strftime('%I:%M %p')} - "
                f"{slot.end_time.strftime('%I:%M %p')}\n"
            )
        return result