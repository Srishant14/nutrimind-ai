# NutriMind AI — Setup Guide

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- npm 9+

### 1. Clone & configure

```bash
# Copy environment template
cp .env.example .env
# Edit .env and fill in your credentials (see IBM Integration below)
```

### 2. Backend setup

```bash
cd backend
python -m venv venv

# Windows
.\venv\Scripts\pip install -r requirements.txt

# macOS/Linux
./venv/bin/pip install -r requirements.txt
```

### 3. Ingest RAG knowledge base

```bash
# Windows
.\venv\Scripts\python -m app.rag.ingest

# macOS/Linux
./venv/bin/python -m app.rag.ingest
```

### 4. Start backend

```bash
# Windows
.\venv\Scripts\uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# macOS/Linux
./venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

API docs available at: http://localhost:8000/api/docs

### 5. Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Frontend available at: http://localhost:5173

---

## IBM Credentials

### IBM watsonx.ai (Required for real AI responses)

1. Go to https://cloud.ibm.com → create a watsonx.ai instance
2. Create a project in watsonx.ai
3. Generate an API key: IBM Cloud → Manage → Access (IAM) → API Keys
4. Set in `.env`:
   ```
   IBM_WATSONX_API_KEY=your_key
   IBM_WATSONX_PROJECT_ID=your_project_id
   IBM_WATSONX_URL=https://us-south.ml.cloud.ibm.com
   IBM_GRANITE_MODEL_ID=ibm/granite-3-8b-instruct
   ```

### IBM Cloudant (Optional — local fallback works without it)

1. Create a Cloudant instance on IBM Cloud
2. Create service credentials with Manager role
3. Set in `.env`:
   ```
   CLOUDANT_URL=https://your-instance.cloudantnosqldb.appdomain.cloud
   CLOUDANT_APIKEY=your_cloudant_api_key
   ```

### USDA FoodData Central (Optional — local Indian food DB works without it)

1. Register at https://fdc.nal.usda.gov/api-guide.html (free)
2. Set in `.env`:
   ```
   USDA_API_KEY=your_usda_key
   ```

---

## Demo Mode

If IBM credentials are not configured, the app runs in **demo mode**:
- All nutrition calculations use the local Indian food database (100+ foods)
- All meal planning uses real nutritional data
- AI chat responses show a clear `[DEMO MODE]` label
- Food logging, dashboard, and diet planner work fully

---

## Running Tests

```bash
cd backend
.\venv\Scripts\python -m pytest tests/ -v --asyncio-mode=auto
```

32 tests covering:
- Configuration loading
- Food database lookups
- Nutrition calculations (BMR, TDEE, macro targets)
- Food log parsing
- Allergy filtering
- Intent classification (agent routing)
- Database persistence
- Health advisory safety rules
- Meal plan generation

---

## Demonstration Workflow

Run the full hackathon demo:

```bash
cd backend
.\venv\Scripts\python demo_workflow.py
```

This exercises: user creation → meal plan generation → food analysis → meal logging → dashboard update → AI chat.
