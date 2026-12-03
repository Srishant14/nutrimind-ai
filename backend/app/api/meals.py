"""Meal logging API endpoints."""
from fastapi import APIRouter, HTTPException
from datetime import datetime, date
import uuid

from app.schemas.models import MealLogCreate, MealLogResponse, NutritionInfo
from app.services.nutrition_calc import sum_nutrition
from app.db.cloudant_client import create_document, get_document, query_documents, update_document

router = APIRouter()
MEALS_DB = "nutrimind_meals"


@router.post("/meals", response_model=MealLogResponse, status_code=201)
async def log_meal(meal: MealLogCreate):
    """Log a meal for a user."""
    total = sum_nutrition([fi.nutrition for fi in meal.food_items])
    meal_id = str(uuid.uuid4())
    logged_at = meal.logged_at or datetime.utcnow()

    dump = meal.model_dump()
    doc = {
        "_id": meal_id,
        "meal_id": meal_id,
        **dump,
        "total_nutrition": total.model_dump(),
        "logged_at": logged_at.isoformat(),
    }
    create_document(MEALS_DB, doc)

    response_data = {
        **dump,
        "meal_id": meal_id,
        "total_nutrition": total,
        "logged_at": logged_at,
    }
    return MealLogResponse(**response_data)


@router.get("/meals")
async def get_meals(user_id: str, date_str: str | None = None, limit: int = 50):
    """Get meals for a user, optionally filtered by date."""
    selector = {"user_id": user_id}
    docs = query_documents(MEALS_DB, selector, limit=limit)

    if date_str:
        docs = [d for d in docs if d.get("logged_at", "").startswith(date_str)]

    return {"meals": docs, "count": len(docs)}


@router.get("/meals/{meal_id}", response_model=MealLogResponse)
async def get_meal(meal_id: str):
    """Get a specific meal by ID."""
    doc = get_document(MEALS_DB, meal_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Meal not found")
    return doc


@router.delete("/meals/{meal_id}")
async def delete_meal(meal_id: str):
    """Delete a meal log entry."""
    from app.db.cloudant_client import delete_document
    success = delete_document(MEALS_DB, meal_id)
    if not success:
        raise HTTPException(status_code=404, detail="Meal not found")
    return {"message": "Meal deleted", "meal_id": meal_id}
