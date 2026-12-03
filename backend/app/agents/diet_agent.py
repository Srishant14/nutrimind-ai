"""
Agent 2: Diet Recommendation Agent

Responsibilities:
- Read user profile and understand dietary goals
- Generate personalized meal plans
- Respect allergies and dietary restrictions
- Use retrieved nutritional data (not LLM-invented values)
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from app.core.granite_client import generate_text_async
from app.services.food_db import lookup_food, INDIAN_FOODS
from app.services.nutrition_calc import scale_nutrition, sum_nutrition, calculate_daily_targets
from app.schemas.models import (
    NutritionInfo, FoodItem, MealPlanItem, DayPlan, MealType
)


# ---------------------------------------------------------------------------
# Template meal plans by diet preference
# ---------------------------------------------------------------------------

VEG_MEAL_TEMPLATES = {
    "breakfast": [
        [("idli", 180), ("sambar", 150), ("coconut chutney", 30)],
        [("poha", 150), ("curd", 100)],
        [("oats", 60), ("milk", 200), ("banana", 120)],
        [("ragi", 80), ("milk", 200)],
        [("upma", 200), ("curd", 100)],
    ],
    "morning_snack": [
        [("almonds", 25), ("apple", 150)],
        [("banana", 120)],
        [("curd", 150)],
        [("peanuts", 30), ("orange", 150)],
    ],
    "lunch": [
        [("cooked rice", 200), ("toor dal", 100), ("spinach", 100), ("curd", 100)],
        [("roti", 120), ("paneer", 100), ("tomato", 100), ("curd", 100)],
        [("cooked rice", 200), ("rajma", 100), ("bhindi", 100)],
        [("roti", 160), ("moong dal", 100), ("carrot", 100), ("curd", 100)],
    ],
    "afternoon_snack": [
        [("curd", 150), ("apple", 150)],
        [("almonds", 20), ("banana", 100)],
        [("coconut water", 300)],
    ],
    "dinner": [
        [("roti", 120), ("toor dal", 100), ("cauliflower", 150), ("curd", 100)],
        [("cooked rice", 150), ("masoor dal", 100), ("peas", 100)],
        [("roti", 120), ("paneer", 80), ("spinach", 150)],
        [("khichdi", 250), ("curd", 100)],
    ],
}

NONVEG_MEAL_TEMPLATES = {
    "breakfast": [
        [("egg", 110), ("bread", 60), ("tomato", 100)],
        [("idli", 180), ("sambar", 150)],
        [("oats", 60), ("milk", 200), ("banana", 120)],
    ],
    "morning_snack": [
        [("almonds", 25), ("apple", 150)],
        [("boiled egg", 55), ("apple", 150)],
    ],
    "lunch": [
        [("cooked rice", 200), ("toor dal", 100), ("chicken breast", 150)],
        [("roti", 120), ("chicken", 150), ("spinach", 100), ("curd", 100)],
        [("cooked rice", 200), ("fish", 150), ("bhindi", 100)],
    ],
    "afternoon_snack": [
        [("curd", 150), ("apple", 150)],
        [("almonds", 20), ("banana", 100)],
    ],
    "dinner": [
        [("roti", 120), ("toor dal", 80), ("chicken breast", 120), ("cauliflower", 150)],
        [("cooked rice", 150), ("fish", 130), ("spinach", 150)],
    ],
}


def _get_templates(diet_pref: str) -> dict:
    if diet_pref in ("non_vegetarian",):
        return NONVEG_MEAL_TEMPLATES
    return VEG_MEAL_TEMPLATES


def _filter_allergens(items: list[tuple], allergies: list[str]) -> list[tuple]:
    """Remove food items that match user allergies."""
    allergen_set = {a.lower() for a in allergies}
    return [item for item in items if not any(allergen in item[0].lower() for allergen in allergen_set)]


def _build_meal(meal_items: list[tuple]) -> MealPlanItem | None:
    """Build a MealPlanItem from a list of (food_name, quantity_g) tuples."""
    food_items = []
    for food_name, quantity_g in meal_items:
        nutrition_per_100g = lookup_food(food_name)
        if nutrition_per_100g is None:
            continue
        scaled = scale_nutrition(nutrition_per_100g, quantity_g)
        food_items.append(FoodItem(
            name=food_name,
            quantity_g=quantity_g,
            serving_description=f"{quantity_g}g",
            nutrition=scaled,
        ))

    if not food_items:
        return None

    total = sum_nutrition([fi.nutrition for fi in food_items])
    return MealPlanItem(
        meal_type=MealType.breakfast,  # Will be overridden
        food_items=food_items,
        total_nutrition=total,
    )


async def generate_meal_plan(
    user_profile: dict,
    days: int = 1,
    custom_instructions: str = "",
) -> list[DayPlan]:
    """
    Generate a meal plan for the given number of days.
    Uses real food data for all nutritional values.
    """
    diet_pref = user_profile.get("diet_preference", "vegetarian")
    allergies = user_profile.get("allergies", [])
    fitness_goal = user_profile.get("fitness_goal", "general_health")
    activity_level = user_profile.get("activity_level", "moderately_active")
    weight = user_profile.get("weight_kg", 65)
    height = user_profile.get("height_cm", 165)
    age = user_profile.get("age", 30)
    sex = user_profile.get("sex", "female")
    meals_per_day = user_profile.get("meals_per_day", 3)

    targets = calculate_daily_targets(weight, height, age, sex, activity_level, fitness_goal)
    templates = _get_templates(diet_pref)

    meal_sequence = ["breakfast", "morning_snack", "lunch", "afternoon_snack", "dinner"]
    if meals_per_day <= 3:
        meal_sequence = ["breakfast", "lunch", "dinner"]
    elif meals_per_day == 4:
        meal_sequence = ["breakfast", "morning_snack", "lunch", "dinner"]

    day_plans = []
    for day_num in range(1, days + 1):
        day_meals = []
        for meal_slot in meal_sequence:
            slot_templates = templates.get(meal_slot, templates.get("breakfast", [[]]))
            # Pick template based on day for variety
            template_idx = (day_num - 1 + meal_sequence.index(meal_slot)) % len(slot_templates)
            meal_items = slot_templates[template_idx]

            # Filter allergens
            meal_items = _filter_allergens(meal_items, allergies)
            if not meal_items:
                meal_items = [("cooked rice", 200)]  # Safe fallback

            meal = _build_meal(meal_items)
            if meal:
                meal.meal_type = MealType(meal_slot) if meal_slot in MealType.__members__ else MealType.breakfast
                day_meals.append(meal)

        daily_total = sum_nutrition([m.total_nutrition for m in day_meals])
        plan_date = (date.today() + timedelta(days=day_num - 1)).isoformat()

        day_plans.append(DayPlan(
            day=day_num,
            date=plan_date,
            meals=day_meals,
            daily_totals=daily_total,
        ))

    # Optionally enrich plan notes with Granite
    if custom_instructions or days >= 1:
        notes_prompt = f"""Create a brief meal plan overview note (2-3 sentences) for this Indian {diet_pref} meal plan.
User goal: {fitness_goal}. Daily calorie target: {targets['calories']:.0f} kcal.
Diet preference: {diet_pref}. {custom_instructions}
Focus on the nutritional strategy and any important tips. Keep it concise."""

        notes = await generate_text_async(notes_prompt, {"max_new_tokens": 150})
    else:
        notes = None

    # Attach targets to first day plan for reference
    target_nutrition = NutritionInfo(
        calories=targets["calories"],
        protein_g=targets["protein_g"],
        carbs_g=targets["carbs_g"],
        fat_g=targets["fat_g"],
        fiber_g=targets["fiber_g"],
        source="calculated",
        is_estimated=False,
    )

    return day_plans, target_nutrition, notes


async def run(query: str, user_context: dict | None = None) -> dict:
    """Entry point called by orchestrator."""
    user_context = user_context or {}
    days = 1
    if "week" in query.lower():
        days = 7

    day_plans, targets, notes = await generate_meal_plan(user_context, days=days, custom_instructions=query)

    # Format for response
    plan_text = _format_plan_text(day_plans, targets)

    return {
        "response": plan_text + (f"\n\n{notes}" if notes else ""),
        "day_plans": [dp.model_dump() for dp in day_plans],
        "targets": targets.model_dump(),
        "sources": ["ICMR-NIN Food Composition", "Local Nutrition Database"],
        "agent": "diet_recommendation",
    }


def _format_plan_text(day_plans: list[DayPlan], targets: NutritionInfo) -> str:
    lines = [f"**Daily Calorie Target: {targets.calories:.0f} kcal | Protein: {targets.protein_g:.0f}g | Carbs: {targets.carbs_g:.0f}g | Fat: {targets.fat_g:.0f}g**\n"]
    for dp in day_plans:
        lines.append(f"\n### Day {dp.day} ({dp.date})")
        for meal in dp.meals:
            lines.append(f"\n**{meal.meal_type.value.replace('_', ' ').title()}** — {meal.total_nutrition.calories:.0f} kcal")
            for fi in meal.food_items:
                lines.append(f"  - {fi.name.title()} ({fi.quantity_g:.0f}g): {fi.nutrition.calories:.0f} kcal, {fi.nutrition.protein_g:.1f}g protein")
        lines.append(f"\n*Day total: {dp.daily_totals.calories:.0f} kcal, {dp.daily_totals.protein_g:.1f}g protein*")
    return "\n".join(lines)
