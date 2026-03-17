# app/agent/state.py — complete rewrite

from typing import Annotated, Optional
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class AppointmentState(TypedDict):
    """
    LangGraph state MUST use TypedDict, not Pydantic BaseModel.

    Why?
    - LangGraph internally uses TypedDict for state management
    - Pydantic BaseModel causes messages to lose metadata
      (like tool_calls) during state transitions
    - add_messages reducer works correctly only with TypedDict
    """

    # Conversation history — add_messages APPENDS, never overwrites
    messages: Annotated[list[BaseMessage], add_messages]

    # Session & context
    session_id: str

    # Optional fields — use total=False pattern via default
    intent: Optional[str]
    specialty: Optional[str]
    selected_doctor_id: Optional[int]
    selected_slot_id: Optional[int]
    booking_id: Optional[str]
    user_name: Optional[str]
    user_phone: Optional[str]
    tool_result: Optional[dict]
    error_message: Optional[str]
    next_action: Optional[str]
    is_complete: bool