"""Diet planning API endpoints."""
from fastapi import APIRouter, HTTPException
from datetime import datetime
import uuid

from app.schemas.models import DietPlanResponse, NutritionInfo
from app.agents.diet_agent import generate_meal_plan
from app.db.cloudant_client import create_document, get_document, query_documents

router = APIRouter()
DIET_DB = "nutrimind_diet_plans"
USERS_DB = "nutrimind_users"


@router.post("/diet/generate")
async def generate_diet_plan(
    user_id: str,
    days: int = 1,
    custom_instructions: str = "",
):
    """Generate a personalized meal plan for a user."""
    user = get_document(USERS_DB, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found. Please create a profile first.")

    day_plans, targets, notes = await generate_meal_plan(
        user_profile=user,
        days=days,
        custom_instructions=custom_instructions,
    )

    plan_id = str(uuid.uuid4())

    # Serialize and store
    plan_doc = {
        "_id": plan_id,
        "plan_id": plan_id,
        "user_id": user_id,
        "generated_at": datetime.utcnow().isoformat(),
        "days": [dp.model_dump() for dp in day_plans],
        "nutritional_targets": targets.model_dump(),
        "notes": notes,
    }
    create_document(DIET_DB, plan_doc)

    return plan_doc


@router.get("/diet/{user_id}")
async def get_diet_plans(user_id: str, limit: int = 5):
    """Get recent diet plans for a user."""
    plans = query_documents(DIET_DB, {"user_id": user_id}, limit=limit)
    return {"plans": plans, "count": len(plans)}


@router.get("/diet/plan/{plan_id}")
async def get_diet_plan(plan_id: str):
    """Get a specific diet plan."""
    plan = get_document(DIET_DB, plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Diet plan not found")
    return plan
