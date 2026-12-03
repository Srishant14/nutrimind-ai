"""
Data ingestion script — populates the RAG vector store with nutrition knowledge.

Run:
    cd backend
    python -m app.rag.ingest

Sources ingested:
- Curated Indian food composition summaries (ICMR-NIN)
- ICMR-NIN dietary guidelines excerpts
- WHO healthy diet guidelines
- General nutrition education content
"""
from __future__ import annotations

import json
import uuid
import structlog

log = structlog.get_logger()

# ---------------------------------------------------------------------------
# Curated nutrition knowledge documents
# ---------------------------------------------------------------------------

NUTRITION_DOCUMENTS = [
    # ICMR-NIN Guidelines
    {
        "text": (
            "Indian Council of Medical Research - National Institute of Nutrition (ICMR-NIN) "
            "Dietary Guidelines for Indians 2024: "
            "A healthy Indian diet should include a variety of foods from different food groups. "
            "Cereals and millets should form the foundation (45-65% of calories). "
            "Pulses, legumes, and dals provide plant protein. "
            "Vegetables and fruits should be consumed in abundance. "
            "Dairy products provide calcium and protein. "
            "Nuts and oilseeds in moderate amounts provide healthy fats. "
            "Limit sugar, salt, and refined oils. "
            "Recommended daily protein intake: 0.8-1.0g per kg body weight for sedentary adults."
        ),
        "source": "ICMR-NIN Dietary Guidelines 2024",
    },
    {
        "text": (
            "ICMR-NIN recommends the following daily dietary intakes for a reference Indian adult: "
            "Energy: 2000-2400 kcal (men), 1800-2100 kcal (women). "
            "Protein: 60g (men), 55g (women). "
            "Fat: 20-30% of total energy. "
            "Carbohydrates: 50-60% of total energy. "
            "Dietary fibre: 25-40g per day. "
            "Calcium: 600mg per day for adults. "
            "Iron: 17mg per day for men, 21mg per day for women. "
            "Vitamin C: 40mg per day. "
            "Folate: 220 mcg per day."
        ),
        "source": "ICMR-NIN RDA 2020",
    },
    {
        "text": (
            "Indian millets and their nutritional benefits: "
            "Ragi (finger millet) is an excellent source of calcium (344mg/100g) and contains "
            "7.3g protein, 72g carbohydrates, and 3.6g dietary fibre per 100g. "
            "Bajra (pearl millet) has 11.6g protein per 100g and is rich in iron (8mg/100g). "
            "Jowar (sorghum) provides 10.4g protein and is gluten-free. "
            "Foxtail millet provides 12.3g protein per 100g. "
            "Millets have a lower glycaemic index than refined wheat and rice, "
            "making them suitable for people managing blood sugar levels. "
            "Millets are drought-resistant and environmentally sustainable."
        ),
        "source": "ICMR-NIN Indian Food Composition Tables",
    },
    {
        "text": (
            "Indian pulses and legumes nutritional composition: "
            "Toor dal (split pigeon pea): 22.3g protein, 57.6g carbs, 1.7g fat per 100g dry weight. "
            "Moong dal (green gram): 24.5g protein, 59.9g carbs, 1.2g fat per 100g. "
            "Chana dal (split Bengal gram): 20.0g protein, 60.0g carbs, 5.0g fat per 100g. "
            "Urad dal (black gram): 25.0g protein, 59.6g carbs, 1.4g fat per 100g. "
            "Masoor dal (red lentil): 25.1g protein, 59.0g carbs, 1.1g fat per 100g. "
            "Pulses are rich in dietary fibre (15-18g/100g), B vitamins, and minerals. "
            "Combining pulses with cereals creates a complete amino acid profile."
        ),
        "source": "ICMR-NIN Indian Food Composition Tables",
    },
    {
        "text": (
            "Paneer (Indian cottage cheese) nutritional profile per 100g: "
            "Calories: 265 kcal, Protein: 18.3g, Fat: 20.8g, Carbohydrates: 1.2g, Calcium: 480mg. "
            "Paneer is an excellent source of complete protein for vegetarians. "
            "It provides high bioavailable calcium essential for bone health. "
            "Paneer contains conjugated linoleic acid (CLA) which may support body composition. "
            "For weight management, choose low-fat paneer made from skimmed milk. "
            "100g paneer is equivalent to approximately 2 cups of milk in protein content."
        ),
        "source": "ICMR-NIN Indian Food Composition Tables",
    },
    {
        "text": (
            "Rice and roti comparison: "
            "White rice (cooked, 100g): 130 kcal, 2.7g protein, 28.7g carbohydrates, 0.4g fibre. "
            "Wheat roti (one piece ~40g): 119 kcal, 3.6g protein, 22.4g carbohydrates, 1.1g fibre. "
            "Brown rice has more fibre (3.5g/100g dry) compared to white rice (0.2g/100g dry). "
            "Roti generally has more protein and fibre than equivalent weight of cooked rice. "
            "Both are good energy sources; choice depends on individual tolerance and preference. "
            "Adding vegetables to rice (pulao) or eating roti with dal increases nutritional density."
        ),
        "source": "ICMR-NIN Indian Food Composition Tables",
    },
    # WHO Guidelines
    {
        "text": (
            "WHO Healthy Diet Guidelines: "
            "A healthy diet helps protect against malnutrition and noncommunicable diseases. "
            "Eat at least 400g of fruits and vegetables per day. "
            "Limit free sugars to less than 10% of total energy intake (ideally less than 5%). "
            "Reduce total fat intake to less than 30% of total energy. "
            "Limit sodium (salt) intake to less than 5g per day. "
            "Ensure adequate intake of dietary fibre (at least 25g per day). "
            "Choose unsaturated fats over saturated and trans fats. "
            "Breastfeed infants exclusively for 6 months."
        ),
        "source": "WHO Healthy Diet Fact Sheet",
    },
    {
        "text": (
            "WHO recommendations for cardiovascular health through diet: "
            "Replace saturated fats with polyunsaturated fats. "
            "Avoid industrially produced trans-fatty acids. "
            "Increase consumption of omega-3 fatty acids from fish, flaxseeds, and walnuts. "
            "Choose whole grains over refined grains. "
            "Eat plenty of vegetables, especially dark leafy greens. "
            "Legumes, nuts, and seeds are heart-healthy protein sources. "
            "Limit red meat and processed meats. "
            "Mediterranean and DASH dietary patterns are associated with reduced cardiovascular risk."
        ),
        "source": "WHO Cardiovascular Disease Prevention",
    },
    # Diabetes-friendly nutrition
    {
        "text": (
            "Diabetes-friendly Indian foods and dietary patterns: "
            "Low glycaemic index foods: moong dal, rajma, chana, most vegetables, bitter gourd. "
            "Medium GI foods: basmati rice, wheat roti, oats, brown rice. "
            "High GI foods to limit: white rice, maida (refined flour), potatoes, sugary drinks. "
            "Bitter gourd (karela) has hypoglycaemic properties and can be included regularly. "
            "Fenugreek seeds (methi) may help reduce blood glucose levels. "
            "Eating ragi instead of white rice can improve glycaemic control. "
            "Portion control is critical: include protein and fibre with every meal to slow glucose absorption. "
            "Note: These are general dietary guidelines, not medical advice. Consult a doctor for diabetes management."
        ),
        "source": "Diabetes-Friendly Indian Nutrition Guide",
    },
    # High-protein vegetarian foods
    {
        "text": (
            "High-protein vegetarian Indian foods (per 100g dry weight): "
            "Soy flour: 43.2g protein. "
            "Urad dal: 25.0g protein. "
            "Moong dal: 24.5g protein. "
            "Masoor dal: 25.1g protein. "
            "Rajma: 22.9g protein. "
            "Paneer: 18.3g protein. "
            "Nuts (almonds, peanuts): 20-25g protein. "
            "Quinoa: 14.1g protein (complete protein). "
            "Tofu: 17g protein. "
            "Greek yogurt/curd: 10g protein per 100g. "
            "High-protein meal strategy: Include a pulse/legume at every main meal. "
            "Combine plant proteins (dal + rice) for complete amino acid profile."
        ),
        "source": "ICMR-NIN Indian Food Composition Tables",
    },
    # Iron and anaemia
    {
        "text": (
            "Iron-rich Indian foods to prevent anaemia: "
            "Non-heme iron sources (vegetarian): spinach (2.7mg/100g), horse gram, bajra, sesame seeds, "
            "garden cress seeds, lotus seeds, dried figs. "
            "Heme iron sources (non-vegetarian): chicken liver (12.8mg/100g), beef, fish. "
            "Vitamin C enhances non-heme iron absorption: combine iron-rich foods with amla, lemon, "
            "tomatoes, bell peppers. "
            "Tea, coffee, and calcium supplements inhibit iron absorption. "
            "ICMR-NIN RDA: Men 17mg/day, Women 21mg/day (pre-menopausal). "
            "Anaemia prevalence is high in India, particularly among women and children."
        ),
        "source": "ICMR-NIN Nutritional Anaemia Guidelines",
    },
    # Calcium
    {
        "text": (
            "Calcium-rich Indian foods: "
            "Ragi (finger millet): 344mg per 100g — the richest plant source of calcium in India. "
            "Paneer: 480mg per 100g. "
            "Milk: 120mg per 100ml. "
            "Curd/yogurt: 121mg per 100g. "
            "Sesame seeds: 975mg per 100g. "
            "Amaranth leaves: 397mg per 100g. "
            "ICMR RDA for calcium: Adults 600mg/day, Pregnant women 1200mg/day. "
            "Adequate vitamin D is essential for calcium absorption. "
            "Oxalates in spinach reduce calcium bioavailability; pair with vitamin D."
        ),
        "source": "ICMR-NIN Mineral Requirements",
    },
    # Weight management
    {
        "text": (
            "Indian dietary strategies for weight management: "
            "Create a moderate calorie deficit of 300-500 kcal/day for gradual weight loss. "
            "Never eat below 1200 kcal/day without medical supervision. "
            "High-fibre foods increase satiety: include vegetables, dals, and whole grains. "
            "Start meals with vegetables or salad to reduce overall calorie intake. "
            "Replace maida (refined flour) products with whole wheat or millets. "
            "Avoid deep-fried foods; opt for steaming, roasting, or stir-frying. "
            "Replace sugary beverages with water, buttermilk, or coconut water. "
            "Eating slowly and mindfully helps prevent overeating. "
            "Protein at each meal helps preserve muscle mass during weight loss."
        ),
        "source": "ICMR-NIN Obesity Prevention Guidelines",
    },
    # Muscle gain
    {
        "text": (
            "Nutritional strategy for muscle gain (vegetarian Indian): "
            "Target protein intake: 1.6-2.2g per kg body weight per day. "
            "Distribute protein across 4-5 meals for optimal muscle protein synthesis. "
            "Best post-workout meal: protein + fast-digesting carbohydrates within 2 hours. "
            "Example post-workout meal: dal + rice + banana or paneer + roti. "
            "Calorie surplus of 200-300 kcal/day supports muscle gain. "
            "Strength training 3-5 times per week is essential alongside nutrition. "
            "Creatine from diet is limited (mostly in meat); vegetarians may benefit from supplementation. "
            "High-protein Indian breakfasts: besan chilla, moong dal chilla, paneer bhurji."
        ),
        "source": "Sports Nutrition for Vegetarian Athletes",
    },
    # Idli and South Indian foods
    {
        "text": (
            "South Indian breakfast foods nutritional profile: "
            "Idli (steamed rice cake, 60g each): ~87 kcal, 2.9g protein, 17g carbs, 0.2g fat, 0.3g fibre. "
            "Fermentation increases B-vitamin content and improves protein digestibility. "
            "Idli with sambar provides complementary amino acids (rice protein + legume protein). "
            "Dosa (100g): 133 kcal, 3.5g protein, 23.5g carbs, 2.9g fat. "
            "Upma (100g): 125 kcal, 3.3g protein, 20g carbs, 3.5g fat. "
            "Adding vegetables to dosa/upma/idli increases fibre and micronutrient content. "
            "Sambar with toor dal and tamarind provides protein, iron, and vitamin C. "
            "Coconut chutney adds healthy fats but is calorie-dense; use in moderation."
        ),
        "source": "ICMR-NIN South Indian Food Composition",
    },
]


def ingest_documents() -> int:
    """Ingest all documents into the RAG vector store."""
    from app.rag.retriever import add_documents, get_collection_count

    texts = [d["text"] for d in NUTRITION_DOCUMENTS]
    metadatas = [{"source": d["source"]} for d in NUTRITION_DOCUMENTS]
    ids = [f"doc_{uuid.uuid4().hex[:8]}" for _ in NUTRITION_DOCUMENTS]

    # Check if already populated
    current_count = get_collection_count()
    if current_count >= len(NUTRITION_DOCUMENTS):
        log.info("RAG store already populated", count=current_count)
        return current_count

    added = add_documents(texts, metadatas, ids)
    log.info("Ingestion complete", added=added, total=get_collection_count())
    return added


if __name__ == "__main__":
    import structlog
    structlog.configure()
    count = ingest_documents()
    print(f"Ingested {count} documents into RAG vector store.")
