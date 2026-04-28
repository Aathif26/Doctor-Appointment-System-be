import asyncio
from datetime import date, time, timedelta
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.doctor import Doctor
from app.models.slot import Slot, SlotStatus


async def seed():
    async with AsyncSessionLocal() as db:
        # ── Idempotency guard ────────────────────────────────────────────────
        existing = await db.execute(select(Doctor).limit(1))
        if existing.scalar_one_or_none():
            print("[SKIP] Database already seeded - skipping.")
            return


        # ── Create Doctors ──────────────────────────────────────────────────
        doctors = [
            Doctor(name="Dr. Arjun Mehta",   specialty="Cardiology",    phone="9876543210", email="arjun@clinic.com"),
            Doctor(name="Dr. Priya Sharma",  specialty="Cardiology",    phone="9876543211", email="priya@clinic.com"),
            Doctor(name="Dr. Ravi Kumar",    specialty="Neurology",     phone="9876543212", email="ravi@clinic.com"),
            Doctor(name="Dr. Sneha Pillai",  specialty="Orthopedics",   phone="9876543213", email="sneha@clinic.com"),
            Doctor(name="Dr. Anil Verma",    specialty="Dermatology",   phone="9876543214", email="anil@clinic.com"),
            Doctor(name="Dr. Meera Nair",    specialty="Pediatrics",    phone="9876543215", email="meera@clinic.com"),
        ]

        db.add_all(doctors)
        await db.flush()          # flush assigns IDs without committing

        # ── Create Slots (next 3 days, 9am–5pm, 1hr each) ──────────────────
        slots = []
        today = date.today()

        for doctor in doctors:
            for day_offset in range(1, 4):         # tomorrow, day after, day after that
                slot_date = today + timedelta(days=day_offset)
                for hour in range(9, 17):          # 9am to 4pm (last slot 4-5pm)
                    slots.append(Slot(
                        doctor_id  = doctor.id,
                        date       = slot_date,
                        start_time = time(hour, 0),
                        end_time   = time(hour + 1, 0),
                        status     = SlotStatus.AVAILABLE,
                    ))

        db.add_all(slots)
        await db.commit()
        print(f"[OK] Seeded {len(doctors)} doctors and {len(slots)} slots!")


if __name__ == "__main__":
    asyncio.run(seed())