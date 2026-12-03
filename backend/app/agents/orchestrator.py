"""
LangGraph Orchestrator — NutriMind AI

Classifies user intent and routes to the appropriate specialized agents.
Uses LangGraph StateGraph for structured agent coordination.

Intent categories:
- nutrition_question: Food nutrition lookup, food facts
- meal_plan_request: Personalized diet plan generation
- food_log: Logging a meal
- health_advisory: Health conditions, preventive nutrition
- general: Catch-all
"""
from __future__ import annotations

from typing import TypedDict, Annotated, Any
import structlog

log = structlog.get_logger()

# ---------------------------------------------------------------------------
# State definition
# ---------------------------------------------------------------------------

class AgentState(TypedDict):
    user_id: str
    query: str
    intent: str
    user_context: dict
    nutrition_result: dict | None
    diet_result: dict | None
    health_result: dict | None
    food_log_result: dict | None
    final_response: str
    sources: list[str]
    agent_used: str


# ---------------------------------------------------------------------------
# Intent classification
# ---------------------------------------------------------------------------

INTENT_PATTERNS = {
    "food_log": [
        "i ate", "i had", "i consumed", "log my", "i drank", "my breakfast",
        "my lunch", "my dinner", "my snack", "i just ate", "log this",
        "add this meal", "track this", "record",
    ],
    "meal_plan_request": [
        "meal plan", "diet plan", "what should i eat", "plan my meals",
        "weekly plan", "daily plan", "suggest meals", "meal schedule",
        "create a plan", "personalized plan", "generate plan",
    ],
    "health_advisory": [
        "diabetes", "heart", "blood pressure", "hypertension", "weight loss tips",
        "healthy eating", "prevention", "cholesterol", "anaemia", "anemia",
        "thyroid", "pcod", "pcos", "kidney", "liver", "cancer", "pregnancy",
        "gut health", "immunity", "energy levels", "fatigue",
    ],
    "nutrition_question": [
        "how much", "nutrition", "calories in", "protein in", "carbs in",
        "fat in", "fibre in", "is healthy", "nutritional value", "nutrients",
        "composition", "contain", "good source", "rich in", "benefits of",
        "compare", "difference between",
    ],
}


def classify_intent(query: str) -> str:
    """Classify user intent from query text."""
    q = query.lower()

    # Priority order: health_advisory > food_log > meal_plan_request > nutrition_question
    priority_order = ["health_advisory", "food_log", "meal_plan_request", "nutrition_question"]
    for intent in priority_order:
        if any(pattern in q for pattern in INTENT_PATTERNS.get(intent, [])):
            return intent

    return "nutrition_question"


# ---------------------------------------------------------------------------
# Node functions
# ---------------------------------------------------------------------------

async def classify_node(state: AgentState) -> dict:
    """Classify the user's intent."""
    intent = classify_intent(state["query"])
    log.info("Intent classified", intent=intent, query=state["query"][:50])
    return {"intent": intent}


async def nutrition_knowledge_node(state: AgentState) -> dict:
    """Run the Nutrition Knowledge Agent."""
    from app.agents.nutrition_agent import run
    result = await run(state["query"], state.get("user_context"))
    return {"nutrition_result": result}


async def diet_recommendation_node(state: AgentState) -> dict:
    """Run the Diet Recommendation Agent."""
    from app.agents.diet_agent import run
    result = await run(state["query"], state.get("user_context"))
    return {"diet_result": result}


async def health_advisory_node(state: AgentState) -> dict:
    """Run the Health Advisory Agent."""
    from app.agents.health_agent import run
    result = await run(state["query"], state.get("user_context"))
    return {"health_result": result}


async def food_log_node(state: AgentState) -> dict:
    """Run the Food Log Agent."""
    from app.agents.food_log_agent import run
    result = await run(state["query"], state.get("user_context"))
    return {"food_log_result": result}


async def compose_response_node(state: AgentState) -> dict:
    """Compose the final response from agent outputs."""
    intent = state.get("intent", "nutrition_question")

    if intent == "food_log" and state.get("food_log_result"):
        result = state["food_log_result"]
        response = result.get("feedback", "Meal logged successfully.")
        agent = "food_log"
        sources = result.get("sources", [])

    elif intent == "meal_plan_request" and state.get("diet_result"):
        result = state["diet_result"]
        response = result.get("response", "")
        agent = "diet_recommendation"
        sources = result.get("sources", [])

        # Optionally append health check
        if state.get("health_result"):
            health = state["health_result"]
            if health.get("warnings"):
                response += "\n\n⚕️ " + "\n".join(health["warnings"])

    elif intent == "health_advisory" and state.get("health_result"):
        result = state["health_result"]
        response = result.get("response", "")
        agent = "health_advisory"
        sources = result.get("sources", [])

        # Enrich with nutrition knowledge if available
        if state.get("nutrition_result"):
            nut = state["nutrition_result"]
            if nut.get("response") and nut["response"] != response:
                response = response + "\n\n---\n**Nutritional Context:**\n" + nut["response"][:500]

    elif state.get("nutrition_result"):
        result = state["nutrition_result"]
        response = result.get("response", "")
        agent = "nutrition_knowledge"
        sources = result.get("sources", [])

    else:
        response = "I couldn't find specific information for your query. Please try rephrasing."
        agent = "none"
        sources = []

    return {
        "final_response": response,
        "agent_used": agent,
        "sources": sources,
    }


# ---------------------------------------------------------------------------
# Routing functions
# ---------------------------------------------------------------------------

def route_after_classify(state: AgentState) -> str:
    intent = state.get("intent", "nutrition_question")
    if intent == "food_log":
        return "food_log"
    elif intent == "meal_plan_request":
        return "diet_recommendation"
    elif intent == "health_advisory":
        return "health_advisory"
    else:
        return "nutrition_knowledge"


def route_after_primary(state: AgentState) -> str:
    intent = state.get("intent", "nutrition_question")
    if intent == "meal_plan_request":
        return "nutrition_knowledge"  # Enrich meal plan with nutrition data
    elif intent == "health_advisory":
        return "nutrition_knowledge"  # Add nutritional context to health advice
    return "compose"


# ---------------------------------------------------------------------------
# Build the graph
# ---------------------------------------------------------------------------

def build_graph():
    """Build and compile the LangGraph agent graph."""
    try:
        from langgraph.graph import StateGraph, END

        graph = StateGraph(AgentState)

        # Add nodes
        graph.add_node("classify", classify_node)
        graph.add_node("nutrition_knowledge", nutrition_knowledge_node)
        graph.add_node("diet_recommendation", diet_recommendation_node)
        graph.add_node("health_advisory", health_advisory_node)
        graph.add_node("food_log", food_log_node)
        graph.add_node("compose", compose_response_node)

        # Entry point
        graph.set_entry_point("classify")

        # Conditional routing after classification
        graph.add_conditional_edges(
            "classify",
            route_after_classify,
            {
                "food_log": "food_log",
                "diet_recommendation": "diet_recommendation",
                "health_advisory": "health_advisory",
                "nutrition_knowledge": "nutrition_knowledge",
            },
        )

        # After primary agents, optionally run supporting agents
        graph.add_conditional_edges(
            "diet_recommendation",
            route_after_primary,
            {
                "nutrition_knowledge": "nutrition_knowledge",
                "compose": "compose",
            },
        )

        graph.add_conditional_edges(
            "health_advisory",
            route_after_primary,
            {
                "nutrition_knowledge": "nutrition_knowledge",
                "compose": "compose",
            },
        )

        # Terminal edges
        graph.add_edge("food_log", "compose")
        graph.add_edge("nutrition_knowledge", "compose")
        graph.add_edge("compose", END)

        return graph.compile()

    except ImportError:
        log.warning("LangGraph not available — using fallback routing")
        return None


# Singleton compiled graph
_graph = None


def get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

async def process_query(
    query: str,
    user_id: str = "anonymous",
    user_context: dict | None = None,
) -> dict:
    """
    Process a user query through the multi-agent pipeline.
    Returns the final response with metadata.
    """
    graph = get_graph()

    initial_state: AgentState = {
        "user_id": user_id,
        "query": query,
        "intent": "",
        "user_context": user_context or {},
        "nutrition_result": None,
        "diet_result": None,
        "health_result": None,
        "food_log_result": None,
        "final_response": "",
        "sources": [],
        "agent_used": "",
    }

    if graph is None:
        # Fallback: direct routing without LangGraph
        return await _fallback_routing(initial_state)

    try:
        final_state = await graph.ainvoke(initial_state)
        return {
            "response": final_state["final_response"],
            "agent_used": final_state["agent_used"],
            "sources": final_state["sources"],
            "intent": final_state["intent"],
            "food_log_data": final_state.get("food_log_result"),
            "diet_plan_data": final_state.get("diet_result"),
        }
    except Exception as exc:
        log.error("Graph execution failed", error=str(exc))
        return await _fallback_routing(initial_state)


async def _fallback_routing(state: AgentState) -> dict:
    """Direct routing when LangGraph is unavailable."""
    intent = classify_intent(state["query"])
    log.info("Fallback routing", intent=intent)

    user_ctx = state.get("user_context", {})
    query = state["query"]

    if intent == "food_log":
        from app.agents.food_log_agent import run
        result = await run(query, user_ctx)
        return {
            "response": result.get("feedback", "Meal analyzed."),
            "agent_used": "food_log",
            "sources": [],
            "intent": intent,
            "food_log_data": result,
        }
    elif intent == "meal_plan_request":
        from app.agents.diet_agent import run
        result = await run(query, user_ctx)
        return {
            "response": result.get("response", ""),
            "agent_used": "diet_recommendation",
            "sources": result.get("sources", []),
            "intent": intent,
            "diet_plan_data": result,
        }
    elif intent == "health_advisory":
        from app.agents.health_agent import run
        result = await run(query, user_ctx)
        return {
            "response": result.get("response", ""),
            "agent_used": "health_advisory",
            "sources": result.get("sources", []),
            "intent": intent,
        }
    else:
        from app.agents.nutrition_agent import run
        result = await run(query, user_ctx)
        return {
            "response": result.get("response", ""),
            "agent_used": "nutrition_knowledge",
            "sources": result.get("sources", []),
            "intent": intent,
        }
