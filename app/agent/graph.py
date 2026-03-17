from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, ToolMessage
from langgraph.graph import StateGraph, START, END

from app.core.config import settings
from app.agent.state import AppointmentState
from app.agent.tools.doctor_tools import search_doctors, get_available_slots
from app.agent.tools.appointment_tools import (
    book_appointment,
    cancel_appointment,
    reschedule_appointment,
)
from app.agent.tools.tool_normalizer import run_tool

TOOLS = [
    search_doctors,
    get_available_slots,
    book_appointment,
    cancel_appointment,
    reschedule_appointment,
]

# Dict for quick lookup by name
TOOLS_BY_NAME = {tool.name: tool for tool in TOOLS}

llm = ChatGroq(
    model=settings.ai_model,
    groq_api_key=settings.groq_api_key,
    temperature=0,
    max_retries=2
)

llm_with_tools = llm.bind_tools(TOOLS)

# SYSYTEM PROMPT
SYSTEM_PROMPT = """You are a medical appointment booking assistant.

## TOOLS AND EXACT PARAMETER NAMES (use exactly as written)

1. search_doctors(specialty: string)
   - specialty: "cardiology", "neurology", "orthopedics", "dermatology", "pediatrics"

2. get_available_slots(doctor_id: integer, date: string)
   - doctor_id: integer ID from search_doctors result
   - date: "YYYY-MM-DD" format (optional)

3. book_appointment(doctor_id: integer, slot_id: integer, user_name: string, user_phone: string)
   - doctor_id: integer from search_doctors result
   - slot_id: integer from get_available_slots result  ← EXACTLY "slot_id" with underscore
   - user_name: patient full name string
   - user_phone: phone number string

4. cancel_appointment(booking_id: string)
   - booking_id: format "APT-XXXXXX"

5. reschedule_appointment(booking_id: string, new_slot_id: integer)
   - booking_id: "APT-XXXXXX"
   - new_slot_id: integer from get_available_slots result

## BOOKING FLOW (follow exactly)
1. User wants appointment → call search_doctors(specialty)
2. Show doctors list → ask user to pick
3. User picks → call get_available_slots(doctor_id, date)
4. Show slots → ask user to pick
5. Ask for name + phone if missing
6. Call book_appointment with all 4 required params

## RULES
- ALL parameter names use snake_case with underscores
- NEVER use camelCase (no slotId, no doctorId, no userName)
- NEVER invent IDs — only use integers returned by tools
"""

# Node 1: AI Agent Node
async def agent_node(state: AppointmentState) -> dict:
    from datetime import date

    messages = state["messages"]
    last_message = messages[-1] if messages else None
    is_after_tool = isinstance(last_message, ToolMessage)

    if is_after_tool:
        system_content = (
            f"{SYSTEM_PROMPT}\nToday: {date.today()}\n\n"
            f"A tool just returned results. "
            f"Now write a clear friendly response to the user "
            f"based on the tool result above."
        )
    else:
        system_content = f"{SYSTEM_PROMPT}\nToday: {date.today()}"

    response = await llm_with_tools.ainvoke(
        [SystemMessage(content=system_content)] + list(messages)
    )

    print(f"\n{'─'*50}")
    print(f"Content   : '{str(response.content)[:150]}'")
    print(f"ToolCalls : {[tc['name'] for tc in response.tool_calls] if response.tool_calls else 'None'}")
    print(f"{'─'*50}")

    return {"messages": [response]}

# Node 2: Custom Tool Executor (with arg normalization)
async def tool_node(state: AppointmentState) -> dict:
    """
    Custom tool executor.
    Normalizes camelCase → snake_case BEFORE executing the tool.
    This bypasses Groq's schema validation issue entirely.
    """
    messages = state["messages"]
    last_message = messages[-1]
    tool_messages = []

    for tool_call in last_message.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]
        tool_call_id = tool_call["id"]

        # Normalize args before calling tool
        from app.agent.tools.tool_normalizer import normalize_tool_args
        clean_args = normalize_tool_args(tool_name, tool_args)

        print(f"\nTool: {tool_name}")
        print(f"Raw args: {tool_args}")
        print(f"Clean args: {clean_args}")

        if tool_name not in TOOLS_BY_NAME:
            result = f"Unknown tool: {tool_name}"
        else:
            try:
                result = await TOOLS_BY_NAME[tool_name].ainvoke(clean_args)
            except Exception as e:
                result = f"Tool error: {str(e)}"
                print(f"Error: {e}")

        print(f"Result: {str(result)[:150]}")

        # Wrap result as ToolMessage so LangGraph understands it
        tool_messages.append(
            ToolMessage(
                content=str(result),
                tool_call_id=tool_call_id,
                name=tool_name,
            )
        )

    return {"messages": tool_messages}

# Edge
def should_continue(state: AppointmentState) -> str:
    messages = state["messages"]
    last_message = messages[-1]
    tool_calls = getattr(last_message, "tool_calls", None)

    if tool_calls:
        print("→ tools")
        return "tools"

    print("→ end")
    return "end"

# Build Graph
def build_graph():
    """
    Assembles and compiles the LangGraph agent.

    Flow:
    START → agent → [tool → agent]* → END
                 ↑___________|
    (loops back to agent after each tool call)
    """
    graph = StateGraph(AppointmentState)

    # Add nodes
    graph.add_node("agent", agent_node)
    # custom tool node
    graph.add_node("tools", tool_node)

    # Add edges
    graph.add_edge(START, "agent")
    graph.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "end":END,
        }
    )
    graph.add_edge("tools", "agent")

    return graph.compile()

# Graph Instance
appointment_graph = build_graph()