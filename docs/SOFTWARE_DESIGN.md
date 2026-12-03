# NutriMind AI — Software Design Document

## 1. System Architecture

```
┌────────────────────────────────────────────────────────┐
│                    Frontend (React + TS)                │
│  Landing │ Onboarding │ Dashboard │ Chat │ Logger │ Plan │
└──────────────────────┬─────────────────────────────────┘
                       │ HTTP / REST / SSE
┌──────────────────────▼─────────────────────────────────┐
│               Backend (FastAPI / Python)                │
│                                                         │
│  API Routes: /users /chat /food /meals /dashboard       │
│              /diet  /health                             │
│                                                         │
│  ┌─────────────────────────────────────────────────┐   │
│  │          LangGraph Orchestrator                 │   │
│  │  Classify Intent → Route → Compose Response     │   │
│  │                                                 │   │
│  │  Agent 1: Nutrition Knowledge                   │   │
│  │  Agent 2: Diet Recommendation                   │   │
│  │  Agent 3: Health Advisory                       │   │
│  │  Agent 4: Food Log & Feedback                   │   │
│  └─────────────────────────────────────────────────┘   │
│                                                         │
│  Services: food_db │ nutrition_calc │ RAG retriever     │
└──────────┬──────────────────────────────────┬──────────┘
           │                                  │
┌──────────▼──────────┐          ┌────────────▼──────────┐
│   IBM watsonx.ai    │          │    IBM Cloudant        │
│   Granite LLM       │          │    Document Store      │
│   Slate Embeddings  │          │    (local fallback)    │
└─────────────────────┘          └───────────────────────┘
           │
┌──────────▼──────────┐
│   ChromaDB (local)  │
│   RAG Vector Store  │
└─────────────────────┘
```

## 2. Multi-Agent Flow

```
User Message
    │
    ▼
classify_intent()
    │
    ├── food_log ──────────────► Food Log Agent ──────────────────► compose
    │                                │
    │                        Nutrition Knowledge Agent (enrich)
    │
    ├── meal_plan_request ───► Diet Recommendation Agent
    │                                │
    │                        Nutrition Knowledge Agent (enrich) ──► compose
    │
    ├── health_advisory ─────► Health Advisory Agent
    │                                │
    │                        Nutrition Knowledge Agent (enrich) ──► compose
    │
    └── nutrition_question ──► Nutrition Knowledge Agent ──────────► compose
```

## 3. Nutrition Calculation (Deterministic)

```
nutrient_amount = (nutrient_per_100g × quantity_g) / 100

BMR (male)   = 88.362 + (13.397 × kg) + (4.799 × cm) − (5.677 × age)
BMR (female) = 447.593 + (9.247 × kg) + (3.098 × cm) − (4.330 × age)
TDEE = BMR × activity_factor
target_calories = TDEE + goal_adjustment
Minimum enforced: 1200 kcal/day
```

## 4. Database Collections

| Collection | Key Fields |
|------------|------------|
| `nutrimind_users` | user_id, name, age, sex, height_cm, weight_kg, activity_level, fitness_goal, diet_preference, allergies, daily_calorie_target |
| `nutrimind_meals` | meal_id, user_id, meal_type, food_items[], total_nutrition, logged_at |
| `nutrimind_diet_plans` | plan_id, user_id, days[], nutritional_targets, generated_at |
| `nutrimind_chats` | conversation_id, user_id, messages[], agent_used |

## 5. Food Data Sources

| Source | Type | Foods Covered |
|--------|------|---------------|
| ICMR-NIN 2017 | Local DB | Indian cereals, pulses, dairy, vegetables, fruits |
| USDA FoodData Central | API | International foods, supplements |
| Estimated | Local DB | Composite dishes (biryani, dal makhani, etc.) |
| RAG (ChromaDB) | Vector | Dietary guidelines, nutrition education |

## 6. Safety Rules

- Minimum 1200 kcal/day enforced in all recommendations
- Health Advisory Agent blocks diagnosis/prescription queries
- Medical disclaimers auto-appended to health-condition responses  
- Allergies filtered at meal plan generation (agent + template level)
- Image portion estimates always flagged as requiring confirmation
- All nutritional values traced to data source (ICMR-NIN / USDA / estimated)

## 7. API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /api/users | Create user profile |
| GET | /api/users/{id} | Get user profile |
| PUT | /api/users/{id} | Update profile |
| POST | /api/chat | AI chat (non-streaming) |
| POST | /api/chat/stream | AI chat (SSE streaming) |
| GET | /api/chat/history/{id} | Chat history |
| POST | /api/food/analyze | Analyze food text/image |
| POST | /api/food/analyze/upload | Upload meal image |
| GET | /api/food/search | Search food database |
| GET | /api/food/{name} | Get food nutrition |
| POST | /api/meals | Log a meal |
| GET | /api/meals | List user meals |
| GET | /api/meals/{id} | Get specific meal |
| DELETE | /api/meals/{id} | Delete meal |
| GET | /api/dashboard | Dashboard data |
| POST | /api/diet/generate | Generate meal plan |
| GET | /api/diet/{user_id} | List user diet plans |
| GET | /api/health/insights | Health insights |
| GET | /api/health-check | Service health |
