import uuid
from sqlalchemy import Column, String, JSON, DateTime, Integer
from sqlalchemy.sql import func
from app.db.base import Base

class ConversationSession(Base):
    __tablename__ = "conversation_sessions"

    id = Column(Integer, primary_key=True)
    session_id = Column(
        String(36),
        unique=True,
        nullable=False,
        default=lambda: str(uuid.uuid4()),
        index=True
    )

    # stores serialized message history as JSON
    messages = Column(JSON, default=list, nullable=False)

    # Extracted context
    context = Column(JSON, default=dict, nullable=False)

    # Tracking
    message_count = Column(Integer, default=0, nullable=False)
    last_intent = Column(String(50), nullable=True)

    # Auto-expire after 24 hrs of inactivity
    expires_at = Column(DateTime(timezone=True), nullable=True)

    def __repr__(self):
        return f"<Session {self.session_id} ({self.message_count} msgs)>"