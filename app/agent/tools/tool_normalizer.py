from langchain_core.tools import BaseTool


def normalize_tool_args(tool_name: str, args: dict) -> dict:
    """
    Converts camelCase keys → snake_case keys.
    Coerce string values to correct types
    Handles all known LLM parameter name variations.
    """
    # Step 1: Key name normalization
    key_mapping = {
        # book_appointment variations
        "slotId": "slot_id",
        "doctorId": "doctor_id",
        "userName": "user_name",
        "userPhone": "user_phone",
        "userId": "user_id",

        # reschedule_appointment variations
        "newSlotId": "new_slot_id",
        "bookingId": "booking_id",

        # get_available_slots variations
        "doctorId": "doctor_id",
    }

    normalized = {}
    for key, value in args.items():
        # Use mapped name if exists, otherwise keep original
        clean_key = key_mapping.get(key, key)
        normalized[clean_key] = value

    # Step 2: Type coercion per tool
    integer_fields = {
        "book_appointment": ["doctor_id", "slot_id"],
        "get_available_slots": ["doctor_id"],
        "reschedule_appointment": ["new_slot_id"],
    }

    string_fields = {
        "cancel_appointment": ["booking_id"],
        "reschedule_appointment": ["booking_id"],
        "book_appointment": ["user_name", "user_phone"],
    }
    # Force integer fields
    for field in integer_fields.get(tool_name, []):
        if field in normalized:
            try:
                normalized[field] = int(normalized[field])
            except (ValueError, TypeError):
                print(f"Could not convert {field}='{normalized[field]}' to int")

    # Force string fields
    for field in string_fields.get(tool_name, []):
        if field in normalized:
            normalized[field] = str(normalized[field])
            
    return normalized


async def run_tool(tool: BaseTool, args: dict) -> str:
    """Run a single tool with normalized args."""
    clean_args = normalize_tool_args(args)
    print(f"\nTool: {tool.name}")
    print(f"Raw args: {args}")
    print(f"Clean: {clean_args}")
    result = await tool.ainvoke(clean_args)
    print(f"Result: {str(result)[:120]}")
    return result