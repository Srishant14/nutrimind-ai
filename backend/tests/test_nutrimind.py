"""
NutriMind AI — Test Suite

Tests cover:
1. Granite API connection
2. Nutrition retrieval
3. RAG retrieval
4. Agent routing
5. Food quantity calculations
6. Meal logging
7. Dashboard calculations
8. Allergy handling
9. API error handling
10. Database persistence
"""
import pytest
import asyncio
from datetime import datetime


# ---------------------------------------------------------------------------
# 1. Configuration & IBM integration status
# ---------------------------------------------------------------------------

def test_settings_load():
    from app.core.config import settings
    assert settings is not None
    assert settings.ibm_watsonx_url.startswith("https://")


def test_granite_integration_status():
    from app.core.granite_client import get_integration_status
    status = get_integration_status()
    assert "watsonx_configured" in status
    assert "demo_mode" in status
    assert "granite_model_id" in status
    print(f"\nIBM Integration Status: {status}")


# ---------------------------------------------------------------------------
# 2. Nutrition retrieval (food database)
# ---------------------------------------------------------------------------

def test_lookup_known_food():
    from app.services.food_db import lookup_food
    result = lookup_food("idli")
    assert result is not None
    assert result.calories > 0
    assert result.protein_g > 0
    assert result.carbs_g > 0


def test_lookup_unknown_food():
    from app.services.food_db import lookup_food
    result = lookup_food("mystery_food_xyz_123")
    assert result is None


def test_lookup_partial_match():
    from app.services.food_db import lookup_food
    result = lookup_food("boiled egg")
    assert result is not None
    assert result.calories > 0


def test_lookup_paneer():
    from app.services.food_db import lookup_food
    result = lookup_food("paneer")
    assert result is not None
    assert result.protein_g >= 15  # paneer is protein-rich
    assert result.calcium_mg is not None and result.calcium_mg > 400


def test_search_foods():
    from app.services.food_db import search_foods
    results = search_foods("dal")
    assert len(results) > 0
    assert any("dal" in r for r in results)


# ---------------------------------------------------------------------------
# 3. RAG retrieval
# ---------------------------------------------------------------------------

def test_rag_collection_accessible():
    """RAG collection should be accessible (empty is OK on first run)."""
    from app.rag.retriever import _get_collection, get_collection_count
    # Should not raise
    count = get_collection_count()
    print(f"\nRAG collection count: {count}")
    assert count >= 0  # 0 is acceptable before ingestion


def test_rag_retrieval_returns_list():
    from app.rag.retriever import retrieve_nutrition_context
    results = retrieve_nutrition_context("protein in dal", n_results=3)
    # Empty is OK if not yet ingested; must return a list
    assert isinstance(results, list)


# ---------------------------------------------------------------------------
# 4. Food quantity calculations
# ---------------------------------------------------------------------------

def test_scale_nutrition():
    from app.services.nutrition_calc import scale_nutrition
    from app.schemas.models import NutritionInfo

    base = NutritionInfo(calories=100, protein_g=5, carbs_g=20, fat_g=2, fiber_g=1, source="test", is_estimated=False)
    scaled = scale_nutrition(base, 50)

    assert scaled.calories == pytest.approx(50.0)
    assert scaled.protein_g == pytest.approx(2.5)
    assert scaled.carbs_g == pytest.approx(10.0)
    assert scaled.fat_g == pytest.approx(1.0)


def test_sum_nutrition():
    from app.services.nutrition_calc import sum_nutrition
    from app.schemas.models import NutritionInfo

    items = [
        NutritionInfo(calories=100, protein_g=5, carbs_g=20, fat_g=2, fiber_g=1),
        NutritionInfo(calories=200, protein_g=10, carbs_g=40, fat_g=4, fiber_g=2),
    ]
    total = sum_nutrition(items)
    assert total.calories == pytest.approx(300.0)
    assert total.protein_g == pytest.approx(15.0)


def test_calculate_daily_targets():
    from app.services.nutrition_calc import calculate_daily_targets

    targets = calculate_daily_targets(
        weight_kg=70, height_cm=175, age=25, sex="male",
        activity_level="moderately_active", fitness_goal="general_health"
    )

    assert targets["calories"] > 1500
    assert targets["calories"] < 4000
    assert targets["protein_g"] > 40
    assert targets["fiber_g"] > 20


def test_calorie_floor():
    """Very low body weight should still produce at least 1200 kcal target."""
    from app.services.nutrition_calc import calculate_daily_targets
    targets = calculate_daily_targets(10, 100, 10, "female", "sedentary", "weight_loss")
    assert targets["calories"] >= 1200


def test_bmr_calculation():
    from app.services.nutrition_calc import calculate_bmr
    # Known approximate value for 70kg, 175cm, 25yo male
    bmr = calculate_bmr(70, 175, 25, "male")
    assert 1600 < bmr < 1900


# ---------------------------------------------------------------------------
# 5. Food log parsing
# ---------------------------------------------------------------------------

def test_parse_food_text_idli():
    from app.agents.food_log_agent import parse_food_text
    result = parse_food_text("I ate 2 idlis and a bowl of sambar")
    names = [r["food_name"] for r in result]
    assert "idli" in names or "sambar" in names


def test_parse_food_text_banana():
    from app.agents.food_log_agent import parse_food_text
    result = parse_food_text("I had a banana with curd")
    names = [r["food_name"] for r in result]
    assert "banana" in names or "curd" in names


def test_estimate_quantity_default():
    from app.agents.food_log_agent import _estimate_quantity
    qty = _estimate_quantity("i ate idli for breakfast", "idli")
    assert qty > 0


def test_estimate_quantity_with_count():
    from app.agents.food_log_agent import _estimate_quantity
    qty = _estimate_quantity("i ate 3 idlis", "idli")
    # Should be ~3 * 60g = 180g
    assert qty == pytest.approx(180.0)


# ---------------------------------------------------------------------------
# 6. Allergy handling
# ---------------------------------------------------------------------------

def test_allergy_filtering():
    from app.agents.diet_agent import _filter_allergens
    items = [("paneer", 100), ("roti", 120), ("milk", 200)]
    filtered = _filter_allergens(items, ["milk", "paneer"])
    names = [i[0] for i in filtered]
    assert "paneer" not in names
    assert "milk" not in names
    assert "roti" in names


def test_allergy_case_insensitive():
    from app.agents.diet_agent import _filter_allergens
    items = [("Paneer", 100), ("roti", 120)]
    filtered = _filter_allergens(items, ["PANEER"])
    names = [i[0] for i in filtered]
    assert "Paneer" not in names


# ---------------------------------------------------------------------------
# 7. Intent classification
# ---------------------------------------------------------------------------

def test_classify_food_log():
    from app.agents.orchestrator import classify_intent
    assert classify_intent("I ate 2 idlis and sambar for breakfast") == "food_log"


def test_classify_meal_plan():
    from app.agents.orchestrator import classify_intent
    assert classify_intent("Create a weekly meal plan for me") == "meal_plan_request"


def test_classify_health_advisory():
    from app.agents.orchestrator import classify_intent
    assert classify_intent("What should I eat for diabetes management?") == "health_advisory"


def test_classify_nutrition_question():
    from app.agents.orchestrator import classify_intent
    assert classify_intent("How much protein is in paneer?") == "nutrition_question"


# ---------------------------------------------------------------------------
# 8. Database persistence (local fallback)
# ---------------------------------------------------------------------------

def test_local_store_create_and_get():
    from app.db.cloudant_client import LocalFileStore
    store = LocalFileStore()
    doc = {"name": "Test User", "email": "test@test.com"}
    result = store.create("test_db", doc)
    assert result["ok"] is True
    doc_id = result["id"]

    retrieved = store.get("test_db", doc_id)
    assert retrieved is not None
    assert retrieved["name"] == "Test User"


def test_local_store_query():
    from app.db.cloudant_client import LocalFileStore
    store = LocalFileStore()
    store.create("test_query_db", {"user_id": "u1", "type": "meal"})
    store.create("test_query_db", {"user_id": "u1", "type": "meal"})
    store.create("test_query_db", {"user_id": "u2", "type": "meal"})

    results = store.query("test_query_db", {"user_id": "u1"})
    assert len(results) >= 2
    assert all(r["user_id"] == "u1" for r in results)


# ---------------------------------------------------------------------------
# 9. Health advisory safety
# ---------------------------------------------------------------------------

def test_hard_stop_check():
    from app.agents.health_agent import _has_hard_stop
    assert _has_hard_stop("What medication should I take?") is True
    assert _has_hard_stop("What food is good for me?") is False


def test_disclaimer_trigger():
    from app.agents.health_agent import _needs_disclaimer
    assert _needs_disclaimer("I have diabetes, what should I eat?") is True
    assert _needs_disclaimer("How much protein is in dal?") is False


# ---------------------------------------------------------------------------
# 10. USDA lookup (requires API key)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_food_nutrition_local():
    """Should succeed without any API key using local DB."""
    from app.services.food_db import get_food_nutrition
    item = await get_food_nutrition("paneer", 100)
    assert item.name == "paneer"
    assert item.nutrition.calories > 0
    assert item.nutrition.protein_g > 0


@pytest.mark.asyncio
async def test_get_food_nutrition_unknown():
    """Unknown food should return item with source=not_found."""
    from app.services.food_db import get_food_nutrition
    item = await get_food_nutrition("xyzzy_unknown_food_999", 100)
    assert item.nutrition.source == "not_found"


# ---------------------------------------------------------------------------
# 11. Meal plan generation (uses local data, no API key needed)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_generate_meal_plan_vegetarian():
    from app.agents.diet_agent import generate_meal_plan

    profile = {
        "diet_preference": "vegetarian",
        "allergies": [],
        "fitness_goal": "general_health",
        "activity_level": "moderately_active",
        "weight_kg": 65,
        "height_cm": 165,
        "age": 28,
        "sex": "female",
        "meals_per_day": 3,
    }

    day_plans, targets, notes = await generate_meal_plan(profile, days=1)
    assert len(day_plans) == 1
    day = day_plans[0]
    assert len(day.meals) >= 3
    assert day.daily_totals.calories > 0
    assert targets.calories > 1000


@pytest.mark.asyncio
async def test_generate_meal_plan_respects_allergy():
    from app.agents.diet_agent import generate_meal_plan

    profile = {
        "diet_preference": "vegetarian",
        "allergies": ["milk", "paneer", "curd"],
        "fitness_goal": "general_health",
        "activity_level": "moderately_active",
        "weight_kg": 65,
        "height_cm": 165,
        "age": 28,
        "sex": "female",
        "meals_per_day": 3,
    }

    day_plans, targets, notes = await generate_meal_plan(profile, days=1)
    for day in day_plans:
        for meal in day.meals:
            for fi in meal.food_items:
                assert fi.name not in ("milk", "paneer", "curd")
