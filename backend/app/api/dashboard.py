"""Dashboard API endpoint."""
from fastapi import APIRouter, HTTPException
from datetime import date, timedelta

from app.schemas.models import DashboardResponse
from app.db.cloudant_client import get_document, query_documents
from app.services.nutrition_calc import sum_nutrition
from app.schemas.models import NutritionInfo, MealLogResponse, MealType

router = APIRouter()
MEALS_DB = "nutrimind_meals"
USERS_DB = "nutrimind_users"


@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(user_id: str, date_str: str | None = None):
    """
    Get dashboard data for a user on a given date.
    Defaults to today.
    """
    today = date_str or date.today().isoformat()

    # Get user targets
    user = get_document(USERS_DB, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    calorie_target = user.get("daily_calorie_target", 2000)

    # Get today's meals
    all_meals = query_documents(MEALS_DB, {"user_id": user_id}, limit=200)
    today_meals = [m for m in all_meals if m.get("logged_at", "").startswith(today)]

    # Sum today's nutrition
    totals = sum_nutrition([
        NutritionInfo(**m["total_nutrition"]) for m in today_meals
        if isinstance(m.get("total_nutrition"), dict)
    ])

    # Weekly data (last 7 days)
    weekly_calories = []
    weekly_protein = []
    for i in range(6, -1, -1):
        day = (date.today() - timedelta(days=i)).isoformat()
        day_meals = [m for m in all_meals if m.get("logged_at", "").startswith(day)]
        day_total = sum_nutrition([
            NutritionInfo(**m["total_nutrition"]) for m in day_meals
            if isinstance(m.get("total_nutrition"), dict)
        ])
        weekly_calories.append({"date": day, "calories": day_total.calories})
        weekly_protein.append({"date": day, "protein_g": day_total.protein_g})

    # Build MealLogResponse objects for today's meals
    meals_today = []
    for m in today_meals:
        try:
            meals_today.append(MealLogResponse(**m))
        except Exception:
            pass

    return DashboardResponse(
        user_id=user_id,
        date=today,
        calorie_consumed=totals.calories,
        calorie_target=calorie_target,
        protein_g=totals.protein_g,
        carbs_g=totals.carbs_g,
        fat_g=totals.fat_g,
        fiber_g=totals.fiber_g,
        meals_logged=len(today_meals),
        meals_today=meals_today,
        weekly_calories=weekly_calories,
        weekly_protein=weekly_protein,
    )
