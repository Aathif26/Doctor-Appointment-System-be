from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, distinct
from typing import Optional
from app.models.doctor import Doctor

class DoctorService:
    """
    All business logic related to doctors.
    Routes call this — never query DB directly in routes.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_all_doctors(
            self,
            specialty: Optional[str] = None
    ) -> list[Doctor]:
        """
        Fetch all active doctors.
        Optionally filter by specialty (case-insensitive).
        """
        query = select(Doctor).where(Doctor.is_active == True)

        if specialty:
            # ilike = case-insensitive LIKE in PostgreSQL
            # User can type "cardio" and match "Cardiology"
            query = query.where(
                Doctor.specialty.ilike(f"%{specialty}%")
            )

        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_doctor_by_id(self, doctor_id: int) -> Optional[Doctor]:
        """Fetch a single doctor by ID."""
        query = select(Doctor).where(
            Doctor.id == doctor_id,
            Doctor.is_active == True
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_specialties(self) -> list[str]:
        """Return all unique specialties — useful for the AI agent."""
        query = select(distinct(Doctor.specialty)).where(Doctor.is_active == True)
        result = await self.db.execute(query)
        return [row[0] for row in result.fetchall()]
