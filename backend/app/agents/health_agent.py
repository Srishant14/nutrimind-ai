"""
Agent 3: Health Advisory Agent

Responsibilities:
- Provide preventive nutrition education
- Explain general dietary patterns
- Identify potentially concerning eating patterns
- Safety-check recommendations
- Flag requests requiring professional guidance

SAFETY RULES:
- Never diagnose diseases
- Never prescribe medication
- Never recommend medication changes
- Never claim confirmed nutrient deficiencies from meal logs alone
- Never recommend dangerously low calorie diets
"""
from __future__ import annotations

from app.core.granite_client import generate_text_async
from app.rag.retriever import retrieve_nutrition_context

DISCLAIMER = (
    "\n\n---\n"
    "*⚕️ Important: This information is for general educational purposes only and is not medical advice. "
    "It does not constitute a diagnosis or treatment recommendation. "
    "Please consult a qualified healthcare professional for personalized medical guidance.*"
)

SAFETY_TOPICS = [
    "diabetes", "heart disease", "hypertension", "kidney", "liver", "cancer",
    "pregnancy", "thyroid", "cholesterol", "pcod", "pcos", "anaemia", "anemia",
]

HARD_STOPS = [
    "diagnose", "cure", "medication", "prescription", "drug", "medicine",
    "insulin dose", "stop medication", "replace doctor",
]


def _needs_disclaimer(query: str) -> bool:
    q = query.lower()
    return any(topic in q for topic in SAFETY_TOPICS)


def _has_hard_stop(query: str) -> bool:
    q = query.lower()
    return any(stop in q for stop in HARD_STOPS)


async def check_safety(recommendation: str, user_context: dict | None = None) -> dict:
    """
    Safety-check a recommendation.
    Returns: {safe: bool, warnings: list[str], modified_recommendation: str}
    """
    warnings = []

    # Check for dangerous calorie restrictions
    if user_context:
        weight = user_context.get("weight_kg", 65)
        # Crude check for very low calorie mentions
        import re
        calorie_mentions = re.findall(r'(\d+)\s*kcal', recommendation.lower())
        for cal in calorie_mentions:
            if int(cal) < 1200:
                warnings.append(
                    f"Warning: Calorie intake below 1200 kcal/day can be harmful. "
                    f"Recommended minimum is 1200 kcal/day for adults."
                )

    if _has_hard_stop(recommendation):
        warnings.append(
            "This response contains medical advice that should not be provided by an AI. "
            "Please consult a healthcare professional."
        )

    return {
        "safe": len(warnings) == 0,
        "warnings": warnings,
        "modified_recommendation": recommendation,
    }


async def run(query: str, user_context: dict | None = None) -> dict:
    """
    Provide health advisory response.
    """
    if _has_hard_stop(query):
        return {
            "response": (
                "I'm designed to provide general nutrition education and cannot give medical advice, "
                "diagnose conditions, or recommend medications. "
                "Please consult a qualified doctor or dietitian for personalized medical guidance."
                + DISCLAIMER
            ),
            "sources": [],
            "agent": "health_advisory",
            "requires_professional": True,
        }

    # Retrieve relevant context
    rag_docs = retrieve_nutrition_context(query, n_results=4)
    rag_context = "\n\n".join([f"[{d['source']}]\n{d['text']}" for d in rag_docs])
    needs_disclaimer = _needs_disclaimer(query)

    user_info = ""
    if user_context:
        user_info = (
            f"User: {user_context.get('age', 'adult')} year old {user_context.get('sex', 'adult')}, "
            f"Goal: {user_context.get('fitness_goal', 'general health')}. "
        )

    prompt = f"""You are a health and nutrition education advisor. 
You provide evidence-based, general dietary guidance for prevention and healthy living.

STRICT RULES:
1. Never diagnose any medical condition
2. Never prescribe medications or supplements beyond food
3. Always recommend professional consultation for medical conditions
4. Only provide general dietary patterns, not medical treatment protocols
5. Clearly label information as educational, not medical advice

{user_info}

USER QUESTION: {query}

RELEVANT NUTRITION GUIDELINES:
{rag_context if rag_context else "Provide guidance based on general nutritional principles."}

Provide helpful, evidence-based dietary education. For any medical conditions mentioned, 
explain general healthy eating patterns associated with that condition but always recommend 
consulting a healthcare professional for personalized guidance."""

    response = await generate_text_async(prompt)

    if needs_disclaimer:
        response += DISCLAIMER

    sources = list({d["source"] for d in rag_docs})

    return {
        "response": response,
        "sources": sources,
        "agent": "health_advisory",
        "requires_professional": needs_disclaimer,
    }
