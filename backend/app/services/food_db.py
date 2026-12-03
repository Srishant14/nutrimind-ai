"""
Food Database Service.

Priority order:
1. Local curated Indian food database (always available, no API key needed)
2. USDA FoodData Central API (requires USDA_API_KEY)

Values are per 100g unless stated otherwise.
Sources: ICMR-NIN Indian Food Composition Tables 2017, USDA FoodData Central.
"""
from __future__ import annotations

import httpx
import structlog
from typing import Optional
from app.schemas.models import NutritionInfo, FoodItem
from app.core.config import settings
from app.services.nutrition_calc import scale_nutrition

log = structlog.get_logger()

# ---------------------------------------------------------------------------
# Curated Indian Food Database (per 100g, source: ICMR-NIN 2017 / USDA)
# ---------------------------------------------------------------------------

INDIAN_FOODS: dict[str, dict] = {
    # --- Cereals & Grains ---
    "idli": {"calories": 58, "protein_g": 1.9, "carbs_g": 11.4, "fat_g": 0.3, "fiber_g": 0.5, "source": "ICMR-NIN"},
    "dosa": {"calories": 133, "protein_g": 3.5, "carbs_g": 23.5, "fat_g": 2.9, "fiber_g": 0.8, "source": "ICMR-NIN"},
    "roti": {"calories": 297, "protein_g": 8.9, "carbs_g": 55.9, "fat_g": 3.7, "fiber_g": 2.7, "source": "ICMR-NIN"},
    "chapati": {"calories": 297, "protein_g": 8.9, "carbs_g": 55.9, "fat_g": 3.7, "fiber_g": 2.7, "source": "ICMR-NIN"},
    "rice": {"calories": 345, "protein_g": 6.8, "carbs_g": 78.2, "fat_g": 0.5, "fiber_g": 0.2, "source": "ICMR-NIN"},
    "cooked rice": {"calories": 130, "protein_g": 2.7, "carbs_g": 28.7, "fat_g": 0.3, "fiber_g": 0.4, "source": "ICMR-NIN"},
    "poha": {"calories": 333, "protein_g": 6.6, "carbs_g": 76.0, "fat_g": 0.5, "fiber_g": 0.5, "source": "ICMR-NIN"},
    "upma": {"calories": 125, "protein_g": 3.3, "carbs_g": 20.0, "fat_g": 3.5, "fiber_g": 1.2, "source": "estimated"},
    "oats": {"calories": 379, "protein_g": 13.4, "carbs_g": 67.7, "fat_g": 6.5, "fiber_g": 10.1, "source": "USDA"},
    "quinoa": {"calories": 368, "protein_g": 14.1, "carbs_g": 64.2, "fat_g": 6.1, "fiber_g": 7.0, "source": "USDA"},
    "bread": {"calories": 265, "protein_g": 9.4, "carbs_g": 49.0, "fat_g": 3.3, "fiber_g": 2.3, "source": "USDA"},
    "brown rice": {"calories": 362, "protein_g": 7.5, "carbs_g": 76.0, "fat_g": 2.7, "fiber_g": 3.5, "source": "USDA"},
    "ragi": {"calories": 328, "protein_g": 7.3, "carbs_g": 72.0, "fat_g": 1.3, "fiber_g": 3.6, "source": "ICMR-NIN"},
    "bajra": {"calories": 361, "protein_g": 11.6, "carbs_g": 67.5, "fat_g": 5.0, "fiber_g": 1.2, "source": "ICMR-NIN"},
    "jowar": {"calories": 349, "protein_g": 10.4, "carbs_g": 72.6, "fat_g": 1.9, "fiber_g": 1.6, "source": "ICMR-NIN"},
    "wheat flour": {"calories": 341, "protein_g": 11.8, "carbs_g": 69.4, "fat_g": 1.7, "fiber_g": 2.7, "source": "ICMR-NIN"},

    # --- Pulses & Legumes ---
    "dal": {"calories": 348, "protein_g": 22.0, "carbs_g": 60.0, "fat_g": 0.8, "fiber_g": 7.9, "source": "ICMR-NIN"},
    "toor dal": {"calories": 335, "protein_g": 22.3, "carbs_g": 57.6, "fat_g": 1.7, "fiber_g": 15.0, "source": "ICMR-NIN"},
    "moong dal": {"calories": 348, "protein_g": 24.5, "carbs_g": 59.9, "fat_g": 1.2, "fiber_g": 16.3, "source": "ICMR-NIN"},
    "chana dal": {"calories": 360, "protein_g": 20.0, "carbs_g": 60.0, "fat_g": 5.0, "fiber_g": 10.6, "source": "ICMR-NIN"},
    "rajma": {"calories": 333, "protein_g": 22.9, "carbs_g": 60.1, "fat_g": 1.3, "fiber_g": 15.2, "source": "ICMR-NIN"},
    "chole": {"calories": 364, "protein_g": 20.5, "carbs_g": 61.0, "fat_g": 6.0, "fiber_g": 12.5, "source": "estimated"},
    "sambar": {"calories": 55, "protein_g": 2.5, "carbs_g": 7.5, "fat_g": 1.5, "fiber_g": 2.0, "source": "estimated"},
    "masoor dal": {"calories": 353, "protein_g": 25.1, "carbs_g": 59.0, "fat_g": 1.1, "fiber_g": 15.6, "source": "ICMR-NIN"},
    "urad dal": {"calories": 349, "protein_g": 25.0, "carbs_g": 59.6, "fat_g": 1.4, "fiber_g": 18.3, "source": "ICMR-NIN"},

    # --- Dairy ---
    "milk": {"calories": 61, "protein_g": 3.4, "carbs_g": 4.7, "fat_g": 3.3, "fiber_g": 0.0, "calcium_mg": 120, "source": "ICMR-NIN"},
    "curd": {"calories": 60, "protein_g": 3.2, "carbs_g": 4.7, "fat_g": 3.0, "fiber_g": 0.0, "calcium_mg": 121, "source": "ICMR-NIN"},
    "yogurt": {"calories": 61, "protein_g": 3.5, "carbs_g": 4.7, "fat_g": 3.3, "fiber_g": 0.0, "calcium_mg": 121, "source": "USDA"},
    "paneer": {"calories": 265, "protein_g": 18.3, "carbs_g": 1.2, "fat_g": 20.8, "fiber_g": 0.0, "calcium_mg": 480, "source": "ICMR-NIN"},
    "ghee": {"calories": 900, "protein_g": 0.3, "carbs_g": 0.0, "fat_g": 99.5, "fiber_g": 0.0, "source": "ICMR-NIN"},
    "butter": {"calories": 717, "protein_g": 0.9, "carbs_g": 0.1, "fat_g": 81.0, "fiber_g": 0.0, "source": "USDA"},
    "cheese": {"calories": 371, "protein_g": 25.0, "carbs_g": 1.3, "fat_g": 29.7, "fiber_g": 0.0, "calcium_mg": 710, "source": "USDA"},

    # --- Eggs & Meat ---
    "egg": {"calories": 155, "protein_g": 12.6, "carbs_g": 1.1, "fat_g": 10.6, "fiber_g": 0.0, "source": "USDA"},
    "boiled egg": {"calories": 155, "protein_g": 12.6, "carbs_g": 1.1, "fat_g": 10.6, "fiber_g": 0.0, "source": "USDA"},
    "chicken breast": {"calories": 165, "protein_g": 31.0, "carbs_g": 0.0, "fat_g": 3.6, "fiber_g": 0.0, "source": "USDA"},
    "chicken": {"calories": 239, "protein_g": 27.3, "carbs_g": 0.0, "fat_g": 13.6, "fiber_g": 0.0, "source": "USDA"},
    "fish": {"calories": 206, "protein_g": 22.1, "carbs_g": 0.0, "fat_g": 12.4, "fiber_g": 0.0, "source": "USDA"},
    "tuna": {"calories": 132, "protein_g": 28.0, "carbs_g": 0.0, "fat_g": 1.3, "fiber_g": 0.0, "source": "USDA"},

    # --- Vegetables ---
    "spinach": {"calories": 23, "protein_g": 2.9, "carbs_g": 3.6, "fat_g": 0.4, "fiber_g": 2.2, "iron_mg": 2.7, "vitamin_c_mg": 28.1, "source": "USDA"},
    "tomato": {"calories": 18, "protein_g": 0.9, "carbs_g": 3.9, "fat_g": 0.2, "fiber_g": 1.2, "vitamin_c_mg": 13.7, "source": "USDA"},
    "onion": {"calories": 40, "protein_g": 1.1, "carbs_g": 9.3, "fat_g": 0.1, "fiber_g": 1.7, "source": "USDA"},
    "potato": {"calories": 77, "protein_g": 2.0, "carbs_g": 17.5, "fat_g": 0.1, "fiber_g": 2.2, "vitamin_c_mg": 19.7, "source": "USDA"},
    "sweet potato": {"calories": 86, "protein_g": 1.6, "carbs_g": 20.1, "fat_g": 0.1, "fiber_g": 3.0, "vitamin_c_mg": 2.4, "source": "USDA"},
    "carrot": {"calories": 41, "protein_g": 0.9, "carbs_g": 9.6, "fat_g": 0.2, "fiber_g": 2.8, "vitamin_c_mg": 5.9, "source": "USDA"},
    "broccoli": {"calories": 34, "protein_g": 2.8, "carbs_g": 6.6, "fat_g": 0.4, "fiber_g": 2.6, "vitamin_c_mg": 89.2, "source": "USDA"},
    "cauliflower": {"calories": 25, "protein_g": 1.9, "carbs_g": 5.0, "fat_g": 0.3, "fiber_g": 2.0, "vitamin_c_mg": 48.2, "source": "USDA"},
    "beans": {"calories": 31, "protein_g": 1.8, "carbs_g": 7.1, "fat_g": 0.1, "fiber_g": 2.7, "source": "USDA"},
    "peas": {"calories": 81, "protein_g": 5.4, "carbs_g": 14.5, "fat_g": 0.4, "fiber_g": 5.1, "source": "USDA"},
    "bitter gourd": {"calories": 17, "protein_g": 1.0, "carbs_g": 3.7, "fat_g": 0.2, "fiber_g": 2.8, "source": "ICMR-NIN"},
    "lauki": {"calories": 15, "protein_g": 0.6, "carbs_g": 3.4, "fat_g": 0.1, "fiber_g": 0.5, "source": "ICMR-NIN"},
    "bhindi": {"calories": 33, "protein_g": 1.9, "carbs_g": 7.5, "fat_g": 0.1, "fiber_g": 3.2, "source": "ICMR-NIN"},
    "eggplant": {"calories": 25, "protein_g": 1.0, "carbs_g": 5.9, "fat_g": 0.2, "fiber_g": 3.0, "source": "USDA"},
    "baingan": {"calories": 25, "protein_g": 1.0, "carbs_g": 5.9, "fat_g": 0.2, "fiber_g": 3.0, "source": "USDA"},
    "cabbage": {"calories": 25, "protein_g": 1.3, "carbs_g": 5.8, "fat_g": 0.1, "fiber_g": 2.5, "vitamin_c_mg": 36.6, "source": "USDA"},
    "cucumber": {"calories": 15, "protein_g": 0.7, "carbs_g": 3.6, "fat_g": 0.1, "fiber_g": 0.5, "source": "USDA"},

    # --- Fruits ---
    "banana": {"calories": 89, "protein_g": 1.1, "carbs_g": 23.0, "fat_g": 0.3, "fiber_g": 2.6, "vitamin_c_mg": 8.7, "source": "USDA"},
    "apple": {"calories": 52, "protein_g": 0.3, "carbs_g": 13.8, "fat_g": 0.2, "fiber_g": 2.4, "vitamin_c_mg": 4.6, "source": "USDA"},
    "mango": {"calories": 60, "protein_g": 0.8, "carbs_g": 14.9, "fat_g": 0.4, "fiber_g": 1.6, "vitamin_c_mg": 36.4, "source": "USDA"},
    "orange": {"calories": 47, "protein_g": 0.9, "carbs_g": 11.8, "fat_g": 0.1, "fiber_g": 2.4, "vitamin_c_mg": 53.2, "source": "USDA"},
    "papaya": {"calories": 43, "protein_g": 0.5, "carbs_g": 11.0, "fat_g": 0.1, "fiber_g": 1.7, "vitamin_c_mg": 61.8, "source": "USDA"},
    "guava": {"calories": 68, "protein_g": 2.6, "carbs_g": 14.3, "fat_g": 1.0, "fiber_g": 5.4, "vitamin_c_mg": 228.3, "source": "USDA"},
    "pomegranate": {"calories": 83, "protein_g": 1.7, "carbs_g": 18.7, "fat_g": 1.2, "fiber_g": 4.0, "vitamin_c_mg": 10.2, "source": "USDA"},
    "grapes": {"calories": 69, "protein_g": 0.7, "carbs_g": 18.1, "fat_g": 0.2, "fiber_g": 0.9, "source": "USDA"},
    "watermelon": {"calories": 30, "protein_g": 0.6, "carbs_g": 7.6, "fat_g": 0.2, "fiber_g": 0.4, "vitamin_c_mg": 8.1, "source": "USDA"},

    # --- Nuts & Seeds ---
    "almonds": {"calories": 579, "protein_g": 21.2, "carbs_g": 21.6, "fat_g": 49.9, "fiber_g": 12.5, "calcium_mg": 264, "source": "USDA"},
    "walnuts": {"calories": 654, "protein_g": 15.2, "carbs_g": 13.7, "fat_g": 65.2, "fiber_g": 6.7, "source": "USDA"},
    "peanuts": {"calories": 567, "protein_g": 25.8, "carbs_g": 16.1, "fat_g": 49.2, "fiber_g": 8.5, "source": "USDA"},
    "cashew": {"calories": 553, "protein_g": 18.2, "carbs_g": 30.2, "fat_g": 43.8, "fiber_g": 3.3, "source": "USDA"},
    "sunflower seeds": {"calories": 584, "protein_g": 20.8, "carbs_g": 20.0, "fat_g": 51.5, "fiber_g": 8.6, "source": "USDA"},
    "flaxseeds": {"calories": 534, "protein_g": 18.3, "carbs_g": 28.9, "fat_g": 42.2, "fiber_g": 27.3, "source": "USDA"},
    "chia seeds": {"calories": 486, "protein_g": 16.5, "carbs_g": 42.1, "fat_g": 30.7, "fiber_g": 34.4, "source": "USDA"},
    "pista": {"calories": 562, "protein_g": 20.6, "carbs_g": 27.5, "fat_g": 45.4, "fiber_g": 10.3, "source": "USDA"},

    # --- Oils & Fats ---
    "coconut oil": {"calories": 862, "protein_g": 0.0, "carbs_g": 0.0, "fat_g": 100.0, "fiber_g": 0.0, "source": "USDA"},
    "olive oil": {"calories": 884, "protein_g": 0.0, "carbs_g": 0.0, "fat_g": 100.0, "fiber_g": 0.0, "source": "USDA"},
    "mustard oil": {"calories": 884, "protein_g": 0.0, "carbs_g": 0.0, "fat_g": 100.0, "fiber_g": 0.0, "source": "ICMR-NIN"},

    # --- Common Dishes ---
    "biryani": {"calories": 190, "protein_g": 8.0, "carbs_g": 28.0, "fat_g": 5.5, "fiber_g": 1.5, "source": "estimated"},
    "khichdi": {"calories": 120, "protein_g": 5.0, "carbs_g": 20.0, "fat_g": 2.5, "fiber_g": 1.5, "source": "estimated"},
    "dal makhani": {"calories": 180, "protein_g": 8.5, "carbs_g": 22.0, "fat_g": 7.0, "fiber_g": 5.0, "source": "estimated"},
    "palak paneer": {"calories": 135, "protein_g": 7.5, "carbs_g": 7.0, "fat_g": 9.0, "fiber_g": 2.5, "source": "estimated"},
    "aloo gobi": {"calories": 85, "protein_g": 2.5, "carbs_g": 12.0, "fat_g": 3.0, "fiber_g": 2.5, "source": "estimated"},
    "pav bhaji": {"calories": 220, "protein_g": 5.5, "carbs_g": 35.0, "fat_g": 7.0, "fiber_g": 4.0, "source": "estimated"},
    "chole bhature": {"calories": 400, "protein_g": 12.0, "carbs_g": 55.0, "fat_g": 15.0, "fiber_g": 7.0, "source": "estimated"},
    "dhokla": {"calories": 160, "protein_g": 5.5, "carbs_g": 28.0, "fat_g": 3.0, "fiber_g": 1.5, "source": "estimated"},
    "uttapam": {"calories": 107, "protein_g": 3.4, "carbs_g": 18.3, "fat_g": 2.5, "fiber_g": 1.2, "source": "estimated"},
    "pongal": {"calories": 105, "protein_g": 4.0, "carbs_g": 18.0, "fat_g": 2.5, "fiber_g": 1.0, "source": "estimated"},
    "rasam": {"calories": 25, "protein_g": 1.0, "carbs_g": 4.5, "fat_g": 0.5, "fiber_g": 0.8, "source": "estimated"},
    "coconut chutney": {"calories": 180, "protein_g": 1.8, "carbs_g": 7.0, "fat_g": 16.0, "fiber_g": 2.5, "source": "estimated"},
    "chapati with sabzi": {"calories": 180, "protein_g": 5.5, "carbs_g": 30.0, "fat_g": 4.5, "fiber_g": 3.0, "source": "estimated"},

    # --- Beverages ---
    "chai": {"calories": 50, "protein_g": 1.5, "carbs_g": 7.0, "fat_g": 1.5, "fiber_g": 0.0, "source": "estimated"},
    "lassi": {"calories": 80, "protein_g": 3.0, "carbs_g": 10.0, "fat_g": 3.0, "fiber_g": 0.0, "source": "estimated"},
    "coconut water": {"calories": 19, "protein_g": 0.7, "carbs_g": 3.7, "fat_g": 0.2, "fiber_g": 1.1, "source": "USDA"},
    "orange juice": {"calories": 45, "protein_g": 0.7, "carbs_g": 10.4, "fat_g": 0.2, "fiber_g": 0.2, "source": "USDA"},

    # --- Protein supplements ---
    "whey protein": {"calories": 400, "protein_g": 80.0, "carbs_g": 10.0, "fat_g": 5.0, "fiber_g": 0.0, "source": "USDA"},
}


def lookup_food(food_name: str) -> Optional[NutritionInfo]:
    """
    Look up a food item in the local database.
    Returns nutrition per 100g or None if not found.
    """
    name_lower = food_name.lower().strip()

    # Exact match
    if name_lower in INDIAN_FOODS:
        data = INDIAN_FOODS[name_lower]
        return NutritionInfo(
            calories=data.get("calories", 0),
            protein_g=data.get("protein_g", 0),
            carbs_g=data.get("carbs_g", 0),
            fat_g=data.get("fat_g", 0),
            fiber_g=data.get("fiber_g", 0),
            sugar_g=data.get("sugar_g"),
            sodium_mg=data.get("sodium_mg"),
            calcium_mg=data.get("calcium_mg"),
            iron_mg=data.get("iron_mg"),
            vitamin_c_mg=data.get("vitamin_c_mg"),
            source=data.get("source", "estimated"),
            is_estimated=data.get("source", "estimated") == "estimated",
        )

    # Partial match
    for key, data in INDIAN_FOODS.items():
        if key in name_lower or name_lower in key:
            return NutritionInfo(
                calories=data.get("calories", 0),
                protein_g=data.get("protein_g", 0),
                carbs_g=data.get("carbs_g", 0),
                fat_g=data.get("fat_g", 0),
                fiber_g=data.get("fiber_g", 0),
                source=data.get("source", "estimated"),
                is_estimated=True,
            )

    return None


async def lookup_food_usda(food_name: str) -> Optional[NutritionInfo]:
    """
    Look up food nutrition from USDA FoodData Central API.
    Returns nutrition per 100g or None.
    """
    if not settings.usda_configured:
        return None

    try:
        url = "https://api.nal.usda.gov/fdc/v1/foods/search"
        params = {
            "query": food_name,
            "api_key": settings.usda_api_key,
            "pageSize": 1,
            "dataType": "SR Legacy,Foundation",
        }
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

        if not data.get("foods"):
            return None

        food = data["foods"][0]
        nutrients = {n["nutrientName"]: n.get("value", 0) for n in food.get("foodNutrients", [])}

        return NutritionInfo(
            calories=nutrients.get("Energy", 0),
            protein_g=nutrients.get("Protein", 0),
            carbs_g=nutrients.get("Carbohydrate, by difference", 0),
            fat_g=nutrients.get("Total lipid (fat)", 0),
            fiber_g=nutrients.get("Fiber, total dietary", 0),
            sugar_g=nutrients.get("Sugars, total including NLEA"),
            sodium_mg=nutrients.get("Sodium, Na"),
            calcium_mg=nutrients.get("Calcium, Ca"),
            iron_mg=nutrients.get("Iron, Fe"),
            vitamin_c_mg=nutrients.get("Vitamin C, total ascorbic acid"),
            source="USDA FoodData Central",
            is_estimated=False,
        )
    except Exception as exc:
        log.warning("USDA lookup failed", food=food_name, error=str(exc))
        return None


async def get_food_nutrition(food_name: str, quantity_g: float = 100.0) -> FoodItem:
    """
    Get nutrition for a food item at the given quantity.
    Tries local DB first, then USDA if configured.
    """
    nutrition_per_100g = lookup_food(food_name)

    if nutrition_per_100g is None:
        nutrition_per_100g = await lookup_food_usda(food_name)

    if nutrition_per_100g is None:
        log.warning("Food not found in any database", food=food_name)
        return FoodItem(
            name=food_name,
            quantity_g=quantity_g,
            nutrition=NutritionInfo(source="not_found", is_estimated=True),
        )

    scaled = scale_nutrition(nutrition_per_100g, quantity_g)

    return FoodItem(
        name=food_name,
        quantity_g=quantity_g,
        nutrition=scaled,
    )


def search_foods(query: str, limit: int = 10) -> list[str]:
    """Search for food names matching the query."""
    query_lower = query.lower()
    return [name for name in INDIAN_FOODS if query_lower in name][:limit]
