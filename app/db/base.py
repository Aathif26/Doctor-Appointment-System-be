from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column, DateTime, func

class Base(DeclarativeBase):
    """
    Base class for ALL SQLAlchemy models.
    Every model inherits from this.
    Automatically adds created_at & updated_at to every table.  
    """

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),        
        nullable=False
    )