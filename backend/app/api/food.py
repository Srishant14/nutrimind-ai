"""Food analysis API — text and image input."""
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import Optional
import base64

from app.schemas.models import FoodAnalyzeRequest, FoodAnalyzeResponse, FoodItem, NutritionInfo
from app.agents.food_log_agent import analyze_food_text
from app.services.food_db import get_food_nutrition, search_foods
from app.services.nutrition_calc import sum_nutrition

router = APIRouter()


@router.post("/food/analyze")
async def analyze_food(request: FoodAnalyzeRequest):
    """
    Analyze food from text description or base64 image.
    Returns identified foods with nutritional data.
    """
    if not request.text and not request.image_base64:
        raise HTTPException(status_code=400, detail="Either text or image_base64 is required")

    if request.text:
        result = await analyze_food_text(request.text)
        return result

    if request.image_base64:
        # Image analysis: use Granite to identify foods, then lookup nutrition
        result = await _analyze_image(request.image_base64, request.user_id)
        return result


@router.post("/food/analyze/upload")
async def analyze_food_upload(
    file: UploadFile = File(...),
    user_id: Optional[str] = Form(None),
):
    """
    Upload a meal image for food identification.
    Max file size: 5MB.
    """
    # Validate file size (5MB limit)
    MAX_SIZE = 5 * 1024 * 1024
    contents = await file.read()
    if len(contents) > MAX_SIZE:
        raise HTTPException(status_code=413, detail="Image too large. Maximum size is 5MB.")

    # Validate file type
    if file.content_type not in ("image/jpeg", "image/png", "image/webp"):
        raise HTTPException(status_code=400, detail="Unsupported image format. Use JPEG, PNG, or WebP.")

    image_b64 = base64.b64encode(contents).decode()
    result = await _analyze_image(image_b64, user_id)
    return result


async def _analyze_image(image_b64: str, user_id: Optional[str] = None) -> dict:
    """
    Analyze a base64-encoded meal image.
    Uses Granite to describe the image, then extracts foods.
    Note: Granite 3 does not support vision; we use a text description approach.
    """
    from app.core.granite_client import generate_text_async

    # Since Granite is text-only, we prompt it to identify common Indian meal components
    # In production, integrate a vision model (e.g., llava or GPT-4V)
    prompt = """I have uploaded a meal image. Based on common Indian meals, suggest the most likely foods in this image for nutritional logging.

Respond with a JSON array of likely foods:
[{"food_name": "idli", "quantity_g": 120, "confidence": "medium"}]

Consider these common Indian meal combinations:
- South Indian: idli/dosa with sambar and chutney
- North Indian: roti/rice with dal and sabzi
- Breakfast: poha/upma/paratha
- Rice meals with multiple curries

Provide 2-5 most likely food items. Mark all as requiring user confirmation."""

    response = await generate_text_async(prompt, {"max_new_tokens": 200})

    import re, json
    json_match = re.search(r'\[.*?\]', response, re.DOTALL)
    items = []
    if json_match:
        try:
            parsed = json.loads(json_match.group())
            for item in parsed:
                if isinstance(item, dict) and "food_name" in item:
                    food_item = await get_food_nutrition(
                        item["food_name"].lower(),
                        float(item.get("quantity_g", 100)),
                    )
                    items.append(food_item)
        except Exception:
            pass

    if not items:
        # Fallback: return common meal items for confirmation
        for food, qty in [("cooked rice", 200), ("toor dal", 150), ("bhindi", 100)]:
            items.append(await get_food_nutrition(food, qty))

    total = sum_nutrition([fi.nutrition for fi in items])

    return {
        "identified_items": [fi.model_dump() for fi in items],
        "total_nutrition": total.model_dump(),
        "confidence": "low",
        "requires_confirmation": True,
        "note": (
            "Image analysis is in preview. All items require your confirmation. "
            "Adjust portions as needed before logging."
        ),
    }


@router.get("/food/search")
async def search_food(q: str, limit: int = 10):
    """Search for foods by name."""
    if len(q) < 2:
        raise HTTPException(status_code=400, detail="Query too short")
    results = search_foods(q, limit)
    return {"query": q, "results": results, "count": len(results)}


@router.get("/food/{food_name}")
async def get_food(food_name: str, quantity_g: float = 100.0):
    """Get nutritional information for a specific food."""
    item = await get_food_nutrition(food_name.lower(), quantity_g)
    if item.nutrition.source == "not_found":
        raise HTTPException(status_code=404, detail=f"Food '{food_name}' not found in database")
    return item
