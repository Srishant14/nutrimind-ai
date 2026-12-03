"""
Agent 1: Nutrition Knowledge Agent

Responsibilities:
- Retrieve food composition information from local DB and USDA
- Search the RAG knowledge base
- Return nutritional data with source references
"""
from __future__ import annotations

from app.rag.retriever import retrieve_nutrition_context
from app.services.food_db import lookup_food, search_foods
from app.core.granite_client import generate_text_async


async def run(query: str, user_context: dict | None = None) -> dict:
    """
    Answer a nutrition knowledge question.
    Returns: {response: str, sources: list[str], foods_found: list}
    """
    # 1. Retrieve relevant documents from RAG
    rag_docs = retrieve_nutrition_context(query, n_results=4)

    # 2. Check if the query mentions specific foods
    foods_mentioned = _extract_food_mentions(query)
    food_facts = []
    for food_name in foods_mentioned:
        nutrition = lookup_food(food_name)
        if nutrition:
            food_facts.append(
                f"- {food_name.title()}: {nutrition.calories:.0f} kcal/100g, "
                f"Protein: {nutrition.protein_g:.1f}g, Carbs: {nutrition.carbs_g:.1f}g, "
                f"Fat: {nutrition.fat_g:.1f}g, Fibre: {nutrition.fiber_g:.1f}g "
                f"(Source: {nutrition.source})"
            )

    # 3. Build context
    rag_context = "\n\n".join([f"[{d['source']}]\n{d['text']}" for d in rag_docs])
    food_context = "\n".join(food_facts) if food_facts else "No specific foods identified in database."

    # 4. User context
    user_info = ""
    if user_context:
        user_info = (
            f"User profile: {user_context.get('name', 'User')}, "
            f"Goal: {user_context.get('fitness_goal', 'general health')}, "
            f"Diet: {user_context.get('diet_preference', 'not specified')}. "
        )

    prompt = f"""You are a knowledgeable nutrition expert specializing in Indian foods and dietary patterns.
Answer the user's question using the provided nutritional data and guidelines.
Always cite your sources. If data is marked as "estimated", say so clearly.
Never invent nutritional values.

{user_info}

QUESTION: {query}

FOOD COMPOSITION DATA:
{food_context}

NUTRITION GUIDELINES & KNOWLEDGE BASE:
{rag_context if rag_context else "No specific documents retrieved. Provide general guidance."}

Provide a clear, accurate, and helpful answer. Include specific nutritional values where available.
Keep your response concise and practical for an Indian user."""

    response = await generate_text_async(prompt)
    sources = list({d["source"] for d in rag_docs})
    if food_facts:
        sources.append("ICMR-NIN / Local Food Database")

    return {
        "response": response,
        "sources": sources,
        "foods_found": [f["food"] for f in _extract_food_data(query)],
        "agent": "nutrition_knowledge",
    }


def _extract_food_mentions(query: str) -> list[str]:
    """Simple keyword extraction to find food names in query."""
    from app.services.food_db import INDIAN_FOODS
    query_lower = query.lower()
    return [food for food in INDIAN_FOODS if food in query_lower][:5]


def _extract_food_data(query: str) -> list[dict]:
    from app.services.food_db import INDIAN_FOODS
    query_lower = query.lower()
    return [{"food": f} for f in INDIAN_FOODS if f in query_lower][:5]
