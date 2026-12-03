"""
Deterministic Nutrition Calculation Engine.

All calculations use:
  nutrient_amount = (nutrient_per_100g * quantity_g) / 100

This module never calls an LLM for nutritional values.
"""
from __future__ import annotations
from typing import Optional
from app.schemas.models import NutritionInfo, FoodItem


def scale_nutrition(nutrition_per_100g: NutritionInfo, quantity_g: float) -> NutritionInfo:
    """Scale nutrition values from per-100g to the given quantity."""
    factor = quantity_g / 100.0
    return NutritionInfo(
        calories=round(nutrition_per_100g.calories * factor, 2),
        protein_g=round(nutrition_per_100g.protein_g * factor, 2),
        carbs_g=round(nutrition_per_100g.carbs_g * factor, 2),
        fat_g=round(nutrition_per_100g.fat_g * factor, 2),
        fiber_g=round(nutrition_per_100g.fiber_g * factor, 2),
        sugar_g=round(nutrition_per_100g.sugar_g * factor, 2) if nutrition_per_100g.sugar_g is not None else None,
        sodium_mg=round(nutrition_per_100g.sodium_mg * factor, 2) if nutrition_per_100g.sodium_mg is not None else None,
        calcium_mg=round(nutrition_per_100g.calcium_mg * factor, 2) if nutrition_per_100g.calcium_mg is not None else None,
        iron_mg=round(nutrition_per_100g.iron_mg * factor, 2) if nutrition_per_100g.iron_mg is not None else None,
        vitamin_c_mg=round(nutrition_per_100g.vitamin_c_mg * factor, 2) if nutrition_per_100g.vitamin_c_mg is not None else None,
        source=nutrition_per_100g.source,
        is_estimated=nutrition_per_100g.is_estimated,
    )


def sum_nutrition(items: list[NutritionInfo]) -> NutritionInfo:
    """Sum nutrition across multiple food items."""
    if not items:
        return NutritionInfo()
    result = NutritionInfo(source="calculated", is_estimated=any(i.is_estimated for i in items))
    result.calories = round(sum(i.calories for i in items), 2)
    result.protein_g = round(sum(i.protein_g for i in items), 2)
    result.carbs_g = round(sum(i.carbs_g for i in items), 2)
    result.fat_g = round(sum(i.fat_g for i in items), 2)
    result.fiber_g = round(sum(i.fiber_g for i in items), 2)

    sugars = [i.sugar_g for i in items if i.sugar_g is not None]
    result.sugar_g = round(sum(sugars), 2) if sugars else None

    sodiums = [i.sodium_mg for i in items if i.sodium_mg is not None]
    result.sodium_mg = round(sum(sodiums), 2) if sodiums else None

    calciums = [i.calcium_mg for i in items if i.calcium_mg is not None]
    result.calcium_mg = round(sum(calciums), 2) if calciums else None

    irons = [i.iron_mg for i in items if i.iron_mg is not None]
    result.iron_mg = round(sum(irons), 2) if irons else None

    vit_cs = [i.vitamin_c_mg for i in items if i.vitamin_c_mg is not None]
    result.vitamin_c_mg = round(sum(vit_cs), 2) if vit_cs else None

    return result


def calculate_meal_nutrition(food_items: list[FoodItem]) -> NutritionInfo:
    """Calculate total nutrition for a list of food items with their quantities."""
    return sum_nutrition([item.nutrition for item in food_items])


# ---------------------------------------------------------------------------
# Daily Requirement Estimation (Harris-Benedict + activity factor)
# ---------------------------------------------------------------------------

ACTIVITY_FACTORS = {
    "sedentary": 1.2,
    "lightly_active": 1.375,
    "moderately_active": 1.55,
    "very_active": 1.725,
    "extra_active": 1.9,
}

GOAL_ADJUSTMENTS = {
    "weight_loss": -500,
    "fat_loss": -400,
    "weight_gain": +300,
    "muscle_gain": +200,
    "maintain": 0,
    "general_health": 0,
}


def calculate_bmr(weight_kg: float, height_cm: float, age: int, sex: str) -> float:
    """Harris-Benedict BMR equation."""
    if sex.lower() == "male":
        return 88.362 + (13.397 * weight_kg) + (4.799 * height_cm) - (5.677 * age)
    else:
        return 447.593 + (9.247 * weight_kg) + (3.098 * height_cm) - (4.330 * age)


def calculate_daily_targets(
    weight_kg: float,
    height_cm: float,
    age: int,
    sex: str,
    activity_level: str,
    fitness_goal: str,
) -> dict:
    """
    Calculate daily calorie and macronutrient targets.
    Returns a dict with keys: calories, protein_g, carbs_g, fat_g, fiber_g
    """
    bmr = calculate_bmr(weight_kg, height_cm, age, sex)
    tdee = bmr * ACTIVITY_FACTORS.get(activity_level, 1.55)
    target_calories = tdee + GOAL_ADJUSTMENTS.get(fitness_goal, 0)
    target_calories = max(1200, target_calories)  # never recommend dangerously low calories

    # Macro split: Protein 25%, Carbs 50%, Fat 25% — adjusted for goal
    if fitness_goal in ("muscle_gain", "weight_gain"):
        protein_pct, carbs_pct, fat_pct = 0.30, 0.45, 0.25
    elif fitness_goal in ("weight_loss", "fat_loss"):
        protein_pct, carbs_pct, fat_pct = 0.30, 0.40, 0.30
    else:
        protein_pct, carbs_pct, fat_pct = 0.25, 0.50, 0.25

    protein_g = round((target_calories * protein_pct) / 4, 1)
    carbs_g = round((target_calories * carbs_pct) / 4, 1)
    fat_g = round((target_calories * fat_pct) / 9, 1)
    fiber_g = 25.0 if sex.lower() == "female" else 38.0  # DRI recommendations

    return {
        "calories": round(target_calories, 0),
        "protein_g": protein_g,
        "carbs_g": carbs_g,
        "fat_g": fat_g,
        "fiber_g": fiber_g,
    }
