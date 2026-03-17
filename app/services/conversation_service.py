from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone, timedelta
from typing import Optional
import uuid

from app.models.conversation import ConversationSession
from app.utils.message_serializer import serialize_messages, deserialize_messages
from langchain_core.messages import BaseMessage


class ConversationService:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_or_create_session(
        self,
        session_id: Optional[str] = None
    ) -> ConversationSession:
        """
        Load existing session OR create new one.
        Sessions expire after 24 hours of inactivity.
        """
        if session_id:
            result = await self.db.execute(
                select(ConversationSession).where(
                    ConversationSession.session_id == session_id
                )
            )
            session = result.scalar_one_or_none()

            # Session exists and not expired
            if session and session.expires_at:
                if session.expires_at > datetime.now(timezone.utc):
                    return session

        # Create fresh session
        new_session = ConversationSession(
            session_id = session_id or str(uuid.uuid4()),
            messages = [],
            context  = {},
            message_count = 0,
            expires_at = datetime.now(timezone.utc) + timedelta(hours=24),
        )
        self.db.add(new_session)
        await self.db.flush()
        return new_session

    async def load_messages(
        self,
        session: ConversationSession
    ) -> list[BaseMessage]:
        """Deserialize stored messages → LangChain objects."""
        if not session.messages:
            return []
        return deserialize_messages(session.messages)

    async def save_messages(
        self,
        session: ConversationSession,
        messages: list[BaseMessage],
        intent: Optional[str] = None,
    ) -> None:
        """
        Serialize LangChain messages → JSON and save to DB.
        Also updates context and refreshes expiry.
        """
        session.messages = serialize_messages(messages)
        session.message_count = len(messages)
        session.last_intent = intent

        # Refresh expiry on every interaction
        session.expires_at = datetime.now(timezone.utc) + timedelta(hours=24)

        await self.db.flush()

    async def clear_session(self, session_id: str) -> None:
        """Clear conversation history for a session."""
        result = await self.db.execute(
            select(ConversationSession).where(
                ConversationSession.session_id == session_id
            )
        )
        session = result.scalar_one_or_none()
        if session:
            session.messages = []
            session.message_count = 0
            session.context = {}
            await self.db.flush()