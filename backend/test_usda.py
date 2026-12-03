import sys; sys.path.insert(0, '.')
from dotenv import load_dotenv; load_dotenv('.env')
from app.core.config import settings
import httpx

print("USDA configured:", settings.usda_configured)
print("Key: ..." + settings.usda_api_key[-8:])

# Test lookup
url = "https://api.nal.usda.gov/fdc/v1/foods/search"
params = {"query": "idli", "api_key": settings.usda_api_key, "pageSize": 3, "dataType": "SR Legacy,Foundation"}
r = httpx.get(url, params=params, timeout=15)
print("Status:", r.status_code)
if r.status_code == 200:
    data = r.json()
    foods = data.get("foods", [])
    print("Foods found:", len(foods))
    for f in foods[:3]:
        name = f.get("description","?")
        cals = next((n["value"] for n in f.get("foodNutrients",[]) if n.get("nutrientName")=="Energy"), "?")
        print("  -", name, "| Energy:", cals, "kcal/100g")
    print("USDA API: CONNECTED")
else:
    print("Error:", r.text[:200])
