"""Health insights API endpoints."""
from fastapi import APIRouter, HTTPException
from datetime import date, timedelta

from app.schemas.models import HealthInsightsResponse, NutrientGap
from app.db.cloudant_client import get_document, query_documents
from app.services.nutrition_calc import sum_nutrition
from app.schemas.models import NutritionInfo

router = APIRouter()
MEALS_DB = "nutrimind_meals"
USERS_DB = "nutrimind_users"


@router.get("/health/insights", response_model=HealthInsightsResponse)
async def get_health_insights(user_id: str, days: int = 7):
    """
    Generate health insights based on logged meals over the past N days.
    Identifies nutrient gaps and provides general dietary recommendations.
    """
    user = get_document(USERS_DB, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Get all meals for the period
    all_meals = query_documents(MEALS_DB, {"user_id": user_id}, limit=500)
    cutoff = (date.today() - timedelta(days=days)).isoformat()
    period_meals = [m for m in all_meals if m.get("logged_at", "") >= cutoff]

    if not period_meals:
        return HealthInsightsResponse(
            user_id=user_id,
            period_days=days,
            nutrient_gaps=[],
            dietary_patterns=["No meals logged in the selected period."],
            recommendations=["Start logging your meals to receive personalized insights."],
        )

    # Calculate daily averages
    daily_totals = sum_nutrition([
        NutritionInfo(**m["total_nutrition"]) for m in period_meals
        if isinstance(m.get("total_nutrition"), dict)
    ])
    n_days = max(len({m.get("logged_at", "")[:10] for m in period_meals}), 1)

    avg_calories = daily_totals.calories / n_days
    avg_protein = daily_totals.protein_g / n_days
    avg_carbs = daily_totals.carbs_g / n_days
    avg_fat = daily_totals.fat_g / n_days
    avg_fiber = daily_totals.fiber_g / n_days

    # Compare to targets
    calorie_target = user.get("daily_calorie_target", 2000)
    protein_target = user.get("daily_protein_target_g", 60)
    carbs_target = user.get("daily_carbs_target_g", 250)
    fat_target = user.get("daily_fat_target_g", 65)
    fiber_target = 30.0

    nutrient_gaps = []

    def _gap(nutrient, consumed, target, unit, low_msg, high_msg):
        if target == 0:
            return
        pct = (consumed / target) * 100
        if pct < 80:
            nutrient_gaps.append(NutrientGap(
                nutrient=nutrient,
                consumed=round(consumed, 1),
                target=round(target, 1),
                unit=unit,
                gap_percent=round(100 - pct, 1),
                recommendation=low_msg,
            ))
        elif pct > 120:
            nutrient_gaps.append(NutrientGap(
                nutrient=nutrient,
                consumed=round(consumed, 1),
                target=round(target, 1),
                unit=unit,
                gap_percent=round(pct - 100, 1),
                recommendation=high_msg,
            ))

    _gap("Protein", avg_protein, protein_target, "g",
         "Consider adding more dal, paneer, curd, eggs, or nuts to your meals.",
         "Protein intake is higher than typical recommendations. This is generally fine for active individuals.")

    _gap("Dietary Fibre", avg_fiber, fiber_target, "g",
         "Include more vegetables, fruits, whole grains, and pulses for fibre.",
         "Good fibre intake! Ensure adequate water intake.")

    _gap("Calories", avg_calories, calorie_target, "kcal",
         "You may be under-eating. Ensure you are meeting your energy needs.",
         "Calorie intake is above target. Review portion sizes if weight loss is your goal.")

    # Dietary pattern analysis
    patterns = []
    meal_types = [m.get("meal_type") for m in period_meals]
    if meal_types.count("breakfast") < n_days * 0.5:
        patterns.append("Breakfast is frequently skipped — consider starting your day with a nutritious meal.")
    if avg_fiber < 15:
        patterns.append("Low fibre intake detected — increase vegetables and whole grains.")
    if avg_protein < protein_target * 0.7:
        patterns.append("Protein intake appears low for your goals.")

    # General recommendations based on goal
    goal = user.get("fitness_goal", "general_health")
    recommendations = _goal_recommendations(goal, avg_calories, calorie_target, avg_protein, protein_target)

    return HealthInsightsResponse(
        user_id=user_id,
        period_days=days,
        nutrient_gaps=nutrient_gaps,
        dietary_patterns=patterns if patterns else ["No significant dietary pattern concerns detected."],
        recommendations=recommendations,
    )


def _goal_recommendations(goal: str, calories: float, cal_target: float, protein: float, prot_target: float) -> list[str]:
    recs = []
    if goal == "muscle_gain":
        if protein < prot_target:
            recs.append("Increase protein intake. Aim for dal, paneer, eggs, or chicken at each main meal.")
        recs.append("Ensure a small calorie surplus (200-300 kcal above maintenance) to support muscle growth.")
        recs.append("Distribute protein across 4-5 meals for optimal muscle protein synthesis.")
    elif goal in ("weight_loss", "fat_loss"):
        recs.append("Maintain a moderate calorie deficit of 300-500 kcal/day for sustainable weight loss.")
        recs.append("Include protein at every meal to preserve muscle mass during weight loss.")
        recs.append("Choose high-volume, low-calorie foods: vegetables, salads, soups, buttermilk.")
    elif goal == "general_health":
        recs.append("Include at least 5 servings of vegetables and fruits daily.")
        recs.append("Choose whole grains (ragi, bajra, brown rice) over refined grains.")
        recs.append("Limit fried foods, sugary beverages, and processed snacks.")

    recs.append("Stay hydrated: aim for 8-10 glasses of water daily.")
    return recs
