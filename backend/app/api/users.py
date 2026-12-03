"""Users API endpoints."""
from fastapi import APIRouter, HTTPException
from datetime import datetime
import uuid

from app.schemas.models import UserCreate, UserResponse
from app.services.nutrition_calc import calculate_daily_targets
from app.db.cloudant_client import create_document, get_document, query_documents

router = APIRouter()
DB = "nutrimind_users"


@router.post("/users", response_model=UserResponse, status_code=201)
async def create_user(user: UserCreate):
    """Create a new user profile."""
    targets = calculate_daily_targets(
        user.weight_kg, user.height_cm, user.age, user.sex,
        user.activity_level.value, user.fitness_goal.value
    )

    user_id = str(uuid.uuid4())
    doc = {
        "_id": user_id,
        **user.model_dump(),
        "user_id": user_id,
        "created_at": datetime.utcnow().isoformat(),
        "daily_calorie_target": targets["calories"],
        "daily_protein_target_g": targets["protein_g"],
        "daily_carbs_target_g": targets["carbs_g"],
        "daily_fat_target_g": targets["fat_g"],
    }
    create_document(DB, doc)
    return UserResponse(**doc)


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: str):
    """Get user profile by ID."""
    doc = get_document(DB, user_id)
    if not doc:
        raise HTTPException(status_code=404, detail="User not found")
    return UserResponse(**doc)


@router.put("/users/{user_id}", response_model=UserResponse)
async def update_user(user_id: str, user: UserCreate):
    """Update user profile."""
    from app.db.cloudant_client import update_document
    existing = get_document(DB, user_id)
    if not existing:
        raise HTTPException(status_code=404, detail="User not found")

    targets = calculate_daily_targets(
        user.weight_kg, user.height_cm, user.age, user.sex,
        user.activity_level.value, user.fitness_goal.value
    )

    doc = {
        **existing,
        **user.model_dump(),
        "user_id": user_id,
        "daily_calorie_target": targets["calories"],
        "daily_protein_target_g": targets["protein_g"],
        "daily_carbs_target_g": targets["carbs_g"],
        "daily_fat_target_g": targets["fat_g"],
    }
    update_document(DB, user_id, doc)
    return UserResponse(**doc)
