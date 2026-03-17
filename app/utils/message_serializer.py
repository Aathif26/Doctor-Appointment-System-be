from langchain_core.messages import (
    BaseMessage,
    HumanMessage,
    AIMessage,
    ToolMessage,
    SystemMessage
)
from typing import Any

def serialize_messages(messages: list[BaseMessage]) -> list[dict]:
    """
    Convert Langchain message Object -> JSON serializable dicts
    For storing in PostgreSQL
    """
    serialized = []
    for msg in messages:
        base = {
            "type": msg.__class__.__name__,
            "content": msg.content,
        }

        # AIMessage may have tool_Calls
        if isinstance(msg, AIMessage):
            base["tool_calls"] = msg.tool_calls or []
            base["response_metadata"] = getattr(msg, "response_metadata", {})

        # ToolMessage has tool_call_id
        if isinstance(msg, ToolMessage):
            base["tool_call_id"] = msg.tool_call_id
            base["name"] = msg.name

        serialized.append(base)

    return serialized

def deserialize_messages(data: list[dict]) -> list[BaseMessage]:
    """
    Convert stored JSON dicts → LangChain message objects.
    For loading from PostgreSQL.
    """
    messages = []
    for item in data:
        msg_type = item.get("type")
        content  = item.get("content", "")

        if msg_type == "HumanMessage":
            messages.append(HumanMessage(content=content))

        elif msg_type == "AIMessage":
            messages.append(AIMessage(
                content    = content,
                tool_calls = item.get("tool_calls", []),
            ))

        elif msg_type == "ToolMessage":
            messages.append(ToolMessage(
                content      = content,
                tool_call_id = item.get("tool_call_id", ""),
                name         = item.get("name", ""),
            ))

        elif msg_type == "SystemMessage":
            messages.append(SystemMessage(content=content))

    return messages