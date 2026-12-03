"""
Pydantic schemas for NutriMind AI.
"""
from __future__ import annotations
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Any
from enum import Enum
from datetime import datetime


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class ActivityLevel(str, Enum):
    sedentary = "sedentary"
    lightly_active = "lightly_active"
    moderately_active = "moderately_active"
    very_active = "very_active"
    extra_active = "extra_active"


class FitnessGoal(str, Enum):
    weight_loss = "weight_loss"
    weight_gain = "weight_gain"
    muscle_gain = "muscle_gain"
    fat_loss = "fat_loss"
    maintain = "maintain"
    general_health = "general_health"


class DietPreference(str, Enum):
    vegetarian = "vegetarian"
    vegan = "vegan"
    eggetarian = "eggetarian"
    non_vegetarian = "non_vegetarian"


class MealType(str, Enum):
    breakfast = "breakfast"
    morning_snack = "morning_snack"
    lunch = "lunch"
    afternoon_snack = "afternoon_snack"
    dinner = "dinner"
    evening_snack = "evening_snack"


# ---------------------------------------------------------------------------
# Nutrition
# ---------------------------------------------------------------------------

class NutritionInfo(BaseModel):
    calories: float = 0.0
    protein_g: float = 0.0
    carbs_g: float = 0.0
    fat_g: float = 0.0
    fiber_g: float = 0.0
    sugar_g: Optional[float] = None
    sodium_mg: Optional[float] = None
    calcium_mg: Optional[float] = None
    iron_mg: Optional[float] = None
    vitamin_c_mg: Optional[float] = None
    source: str = "estimated"
    is_estimated: bool = True


class FoodItem(BaseModel):
    food_id: Optional[str] = None
    name: str
    quantity_g: float = 100.0
    serving_description: Optional[str] = None
    nutrition: NutritionInfo = Field(default_factory=NutritionInfo)


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------

class UserCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    age: int = Field(..., ge=5, le=120)
    sex: str = Field(..., pattern="^(male|female|other)$")
    height_cm: float = Field(..., ge=50, le=300)
    weight_kg: float = Field(..., ge=10, le=500)
    activity_level: ActivityLevel
    fitness_goal: FitnessGoal
    diet_preference: DietPreference
    meals_per_day: int = Field(default=3, ge=1, le=8)
    allergies: List[str] = Field(default_factory=list)
    dislikes: List[str] = Field(default_factory=list)
    health_conditions: List[str] = Field(default_factory=list)


class UserResponse(UserCreate):
    user_id: str
    created_at: datetime
    daily_calorie_target: Optional[float] = None
    daily_protein_target_g: Optional[float] = None
    daily_carbs_target_g: Optional[float] = None
    daily_fat_target_g: Optional[float] = None


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------

class ChatMessage(BaseModel):
    role: str = Field(..., pattern="^(user|assistant|system)$")
    content: str


class ChatRequest(BaseModel):
    user_id: str
    message: str = Field(..., min_length=1, max_length=2000)
    conversation_id: Optional[str] = None
    stream: bool = False


class ChatResponse(BaseModel):
    conversation_id: str
    message: str
    sources: List[str] = Field(default_factory=list)
    agent_used: Optional[str] = None
    is_demo: bool = False


# ---------------------------------------------------------------------------
# Food Analysis
# ---------------------------------------------------------------------------

class FoodAnalyzeRequest(BaseModel):
    text: Optional[str] = None
    image_base64: Optional[str] = None
    user_id: Optional[str] = None


class FoodAnalyzeResponse(BaseModel):
    identified_items: List[FoodItem]
    total_nutrition: NutritionInfo
    confidence: str = "estimated"
    requires_confirmation: bool = True
    raw_description: Optional[str] = None


# ---------------------------------------------------------------------------
# Meal Log
# ---------------------------------------------------------------------------

class MealLogCreate(BaseModel):
    user_id: str
    meal_type: MealType
    food_items: List[FoodItem]
    notes: Optional[str] = None
    logged_at: Optional[datetime] = None


class MealLogResponse(MealLogCreate):
    meal_id: str
    total_nutrition: NutritionInfo
    logged_at: datetime


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

class DashboardResponse(BaseModel):
    user_id: str
    date: str
    calorie_consumed: float
    calorie_target: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fiber_g: float
    meals_logged: int
    meals_today: List[MealLogResponse]
    weekly_calories: List[dict]
    weekly_protein: List[dict]


# ---------------------------------------------------------------------------
# Diet Plan
# ---------------------------------------------------------------------------

class MealPlanItem(BaseModel):
    meal_type: MealType
    food_items: List[FoodItem]
    total_nutrition: NutritionInfo
    prep_notes: Optional[str] = None


class DayPlan(BaseModel):
    day: int
    date: Optional[str] = None
    meals: List[MealPlanItem]
    daily_totals: NutritionInfo


class DietPlanResponse(BaseModel):
    plan_id: str
    user_id: str
    generated_at: datetime
    days: List[DayPlan]
    nutritional_targets: NutritionInfo
    notes: Optional[str] = None


# ---------------------------------------------------------------------------
# Health Insights
# ---------------------------------------------------------------------------

class NutrientGap(BaseModel):
    nutrient: str
    consumed: float
    target: float
    unit: str
    gap_percent: float
    recommendation: str


class HealthInsightsResponse(BaseModel):
    user_id: str
    period_days: int
    nutrient_gaps: List[NutrientGap]
    dietary_patterns: List[str]
    recommendations: List[str]
    disclaimer: str = (
        "These insights are for general educational purposes only. "
        "They are not medical advice and do not constitute a diagnosis. "
        "Please consult a qualified healthcare professional for personalized medical guidance."
    )
