"""
Agent 4: Food Log and Feedback Agent

Responsibilities:
- Parse text meal descriptions into structured food items
- Process confirmed image-based food identification
- Estimate quantities
- Retrieve nutritional values from food DB
- Calculate nutrients
- Generate meal feedback
"""
from __future__ import annotations

import re
import json
from app.core.granite_client import generate_text_async
from app.services.food_db import lookup_food, get_food_nutrition, INDIAN_FOODS
from app.services.nutrition_calc import scale_nutrition, sum_nutrition
from app.schemas.models import FoodItem, NutritionInfo


# ---------------------------------------------------------------------------
# Default portion sizes (grams) for common foods
# ---------------------------------------------------------------------------

DEFAULT_PORTIONS = {
    "idli": 60,       # one idli
    "dosa": 100,
    "roti": 40,       # one roti
    "chapati": 40,
    "cooked rice": 150,  # one katori
    "rice": 150,
    "dal": 150,
    "sambar": 150,
    "curd": 100,
    "milk": 240,      # one glass
    "banana": 120,
    "apple": 150,
    "mango": 100,
    "egg": 55,        # one egg
    "boiled egg": 55,
    "paneer": 100,
    "chicken breast": 150,
    "chicken": 150,
    "fish": 150,
    "oats": 60,       # one serving dry
    "bread": 60,      # 2 slices
    "chai": 150,      # one cup
    "lassi": 200,
}

# Common quantity words
QUANTITY_WORDS = {
    "half": 0.5, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "a": 1, "an": 1, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5,
    "1/2": 0.5, "1/4": 0.25, "quarter": 0.25, "couple": 2,
}

CONTAINER_SIZES = {
    "small bowl": 150, "bowl": 200, "large bowl": 300,
    "cup": 240, "glass": 240, "small cup": 180,
    "plate": 300, "katori": 150, "serving": 100,
    "piece": None,  # depends on food
    "slice": None,
}


def parse_food_text(text: str) -> list[dict]:
    """
    Parse a natural language food description into structured food items.
    Returns list of {food_name: str, quantity_g: float, quantity_description: str}
    """
    text_lower = text.lower()
    found_items = []

    # Find all known foods mentioned in the text
    mentioned_foods = []
    for food_name in sorted(INDIAN_FOODS.keys(), key=len, reverse=True):  # longer names first
        if food_name in text_lower and food_name not in [f["food_name"] for f in found_items]:
            mentioned_foods.append(food_name)

    for food_name in mentioned_foods:
        # Find quantity near this food mention
        quantity_g = _estimate_quantity(text_lower, food_name)
        found_items.append({
            "food_name": food_name,
            "quantity_g": quantity_g,
            "quantity_description": f"{quantity_g:.0f}g (estimated)",
        })

    return found_items


def _estimate_quantity(text: str, food_name: str) -> float:
    """Estimate quantity in grams from text context around the food name."""
    default_g = DEFAULT_PORTIONS.get(food_name, 100)

    # Find position of food in text
    pos = text.find(food_name)
    if pos == -1:
        return default_g

    # Look at the 50 chars before the food name for quantity words
    context = text[max(0, pos - 50): pos + len(food_name) + 20]

    # Check for numeric patterns like "2 idlis", "150g rice"
    gram_match = re.search(r'(\d+)\s*g(?:rams?)?\s+' + re.escape(food_name), context)
    if gram_match:
        return float(gram_match.group(1))

    # Check for count + food
    count_match = re.search(r'(\d+(?:\.\d+)?)\s+' + re.escape(food_name), context)
    if count_match:
        count = float(count_match.group(1))
        return count * default_g

    # Check word-based quantities
    for word, multiplier in QUANTITY_WORDS.items():
        if re.search(rf'\b{re.escape(word)}\s+{re.escape(food_name)}', context):
            return multiplier * default_g

    # Check container sizes
    for container, size_g in CONTAINER_SIZES.items():
        if container in context and size_g:
            return float(size_g)

    return default_g


async def analyze_food_text(text: str, user_context: dict | None = None) -> dict:
    """
    Analyze a natural language food description.
    Returns identified foods with nutritional data.
    """
    # First try rule-based parsing
    parsed_items = parse_food_text(text)

    # If we found less than expected, use Granite to help parse
    if not parsed_items:
        parsed_items = await _granite_parse(text)

    # Build food items with nutrition
    food_items = []
    for item in parsed_items:
        food_name = item["food_name"]
        quantity_g = item.get("quantity_g", 100)

        nutrition_per_100g = lookup_food(food_name)
        if nutrition_per_100g is None:
            nutrition_per_100g = NutritionInfo(source="not_found", is_estimated=True)
            scaled = nutrition_per_100g
        else:
            scaled = scale_nutrition(nutrition_per_100g, quantity_g)

        food_items.append(FoodItem(
            name=food_name,
            quantity_g=quantity_g,
            serving_description=item.get("quantity_description"),
            nutrition=scaled,
        ))

    total_nutrition = sum_nutrition([fi.nutrition for fi in food_items])

    # Generate feedback
    feedback = await _generate_meal_feedback(food_items, total_nutrition, user_context)

    return {
        "identified_items": [fi.model_dump() for fi in food_items],
        "total_nutrition": total_nutrition.model_dump(),
        "feedback": feedback,
        "confidence": "estimated" if any(fi.nutrition.is_estimated for fi in food_items) else "calculated",
        "requires_confirmation": True,
        "agent": "food_log",
    }


async def _granite_parse(text: str) -> list[dict]:
    """Use Granite to extract food items when rule-based parsing fails."""
    prompt = f"""Extract food items from this meal description. For each food item, identify:
1. The food name (use common Indian food names)
2. Approximate quantity in grams

Meal description: "{text}"

Respond with a JSON array only, like:
[{{"food_name": "idli", "quantity_g": 120}}, {{"food_name": "sambar", "quantity_g": 150}}]

Only include foods you can identify. Use grams as the unit."""

    response = await generate_text_async(prompt, {"max_new_tokens": 200})

    try:
        import re
        json_match = re.search(r'\[.*?\]', response, re.DOTALL)
        if json_match:
            items = json.loads(json_match.group())
            # Validate and normalize
            result = []
            for item in items:
                if isinstance(item, dict) and "food_name" in item:
                    result.append({
                        "food_name": item["food_name"].lower().strip(),
                        "quantity_g": float(item.get("quantity_g", 100)),
                        "quantity_description": f"{item.get('quantity_g', 100):.0f}g (AI estimated)",
                    })
            return result
    except Exception:
        pass

    return []


async def _generate_meal_feedback(
    food_items: list[FoodItem],
    total: NutritionInfo,
    user_context: dict | None,
) -> str:
    """Generate a brief nutritional feedback message for the meal."""
    if not food_items:
        return "No foods identified in the description."

    foods_summary = ", ".join([f"{fi.name} ({fi.quantity_g:.0f}g)" for fi in food_items])
    user_goal = user_context.get("fitness_goal", "general health") if user_context else "general health"

    prompt = f"""Provide a brief (2-3 sentences) nutritional assessment of this meal for someone with goal: {user_goal}.

Meal: {foods_summary}
Calories: {total.calories:.0f} kcal | Protein: {total.protein_g:.1f}g | Carbs: {total.carbs_g:.1f}g | Fat: {total.fat_g:.1f}g | Fibre: {total.fiber_g:.1f}g

Briefly note: 1) Overall nutritional value, 2) One strength, 3) One improvement suggestion if relevant.
Keep it positive, practical and specific."""

    return await generate_text_async(prompt, {"max_new_tokens": 150})


async def run(query: str, user_context: dict | None = None) -> dict:
    """Entry point called by orchestrator."""
    return await analyze_food_text(query, user_context)
