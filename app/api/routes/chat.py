from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from langchain_core.messages import HumanMessage, AIMessage

from app.db.session import get_db
from app.schemas.appointment import ChatMessage, ChatResponse
from app.agent.graph import appointment_graph
from app.services.conversation_service import ConversationService
from app.services.language_services import LanguageService
from app.core.rate_limit import limiter

router = APIRouter(prefix="/chat", tags=["Chat"])

def apply_sliding_window(
        messages: list,
        max_messages: int = 20
) -> list:
    """
    Keep only last N messages to prevent LLM token overflow.
    Always preserves the FIRST message (original user intent)
    so AI never loses context of what user originally wanted.

    Example:
      50 messages → sends only last 20 to LLM
      Full 50 still saved in DB for history
    """
    if len(messages) <= max_messages:
        return messages
    
    # Always keep first message + last (max_messages - 1)
    return [messages[0]] + messages[-(max_messages - 1):]

def extract_final_reply(messages: list) -> str:
    """Find last AIMessage with actual text content."""
    for message in reversed(messages):
        # Must be AIMessage (not ToolMessage or HumanMessage)
        if not isinstance(message, AIMessage):
            continue
        content = message.content
        if isinstance(content, str) and content.strip():
            return content.strip()
        if isinstance(content, list):
            parts = [
                b.get("text", "") for b in content
                if isinstance(b, dict) and b.get("type") == "text"
            ]
            combined = " ".join(parts).strip()
            if combined:
                return combined
    return "I'm sorry, I couldn't process that. Could you please rephrase?"

@router.post("/", response_model=ChatResponse)
@limiter.limit("30/minute")
async def chat(
    request: Request,
    message: ChatMessage,
    db: AsyncSession = Depends(get_db),
):
    """
    Pipeline:
    1. Detect user language (auto or manual override)
    2. Translate input → English
    3. Load conversation history from DB
    4. Run LangGraph agent (always in English)
    5. Translate AI response → user's language
    6. Save updated history to DB
    7. Return translated response

    Main chat endpoint:
    - Multi-language support (auto-detect + translate)
    - Persistent memory (PostgreSQL)
    - Sliding window (token management)
    """
    # Load ir create session from db
    conv_service = ConversationService(db)
    lang_service = LanguageService()

    # Step 1: Load/create session
    session = await conv_service.get_or_create_session(message.session_id)

    # Step 2: Detect Language
    # Use provided language OR auto-detect
    user_lang = message.language or lang_service.detect_language(message.message)
    lang_name = lang_service.get_language_name(user_lang)

    print(f"\n{'='*55}")
    print(f"SESSION  : {session.session_id[:8]}...")
    print(f"LANGUAGE : {lang_name} ({user_lang})")
    print(f"INPUT    : '{message.message}'")

    # Step 3: Translate input to English
    english_input = await lang_service.translate_to_english(
        message.message, user_lang
    )
    print(f"TRANSLATED INPUT: '{english_input}'")

    # Step 4: Load history + add new message
    full_history = await conv_service.load_messages(session)
    # Add new user message
    full_history.append(HumanMessage(content=message.message))

    # Apply sliding window for LLM (but save full history to DB)
    windowed_history = apply_sliding_window(full_history, max_messages=20)

    try:
        # Run through LangGraph
        result = await appointment_graph.ainvoke({
            "messages"          : windowed_history,
            "session_id"        : session.session_id,
            "intent"            : None,
            "specialty"         : None,
            "selected_doctor_id": None,
            "selected_slot_id"  : None,
            "booking_id"        : None,
            "user_name"         : None,
            "user_phone"        : None,
            "tool_result"       : None,
            "error_message"     : None,
            "next_action"       : None,
            "is_complete"       : False,
        })

        all_messages = result["messages"]
        english_reply = extract_final_reply(all_messages)
        intent = result.get("intent")

        print(f"AI REPLY (EN): '{english_reply[:100]}'")

        # Step 5: Translate reply back to user's language
        final_reply = await lang_service.translate_to_user_language(
            english_reply, user_lang
        )

        print(f"FINAL REPLY  : '{final_reply[:100]}'")
        print(f"{'='*55}\n")

        # Step 6: Save FULL history to DB
        await conv_service.save_messages(
            session = session,
            messages=full_history + all_messages[len(windowed_history):],
            intent=intent,
        )

        return ChatResponse(
            reply = final_reply,
            session_id = session.session_id,
            intent = result.get("intent"),
            detected_language = user_lang,
            language_name = lang_name
        )

    except Exception as e:
        import traceback
        traceback.print_exc()
        
        error_reply = await lang_service.translate_error(user_lang)
        
        return ChatResponse(
            reply=error_reply,
            session_id=session.session_id,
            intent="error",
            detected_language = user_lang,
        )
    
@router.delete("/{session_id}")
async def clear_conversation(
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Clear a conversation session — start fresh."""
    conv_service = ConversationService(db)
    await conv_service.clear_session(session_id)
    return {
        "message": "Conversation cleared", 
        "session_id": session_id
    }