# IBM Integration Documentation — NutriMind AI

## Services Used

| Service | Purpose | Status |
|---------|---------|--------|
| IBM watsonx.ai | Granite LLM inference + embeddings | Requires credentials |
| IBM Granite (ibm/granite-3-8b-instruct) | Primary LLM for all AI responses | Via watsonx.ai |
| IBM Cloudant | Persistent document storage | Requires credentials |
| IBM Cloud | Cloud infrastructure | Deployment target |

---

## IBM Granite (watsonx.ai)

**Client:** [`backend/app/core/granite_client.py`](../backend/app/core/granite_client.py)

### Authentication
- Uses IBM Cloud IAM API key authentication
- Credentials passed via `ibm_watsonx_ai.Credentials(url=..., api_key=...)`

### API Calls Made

| Function | Model | Purpose |
|----------|-------|---------|
| `generate_text()` | `ibm/granite-3-8b-instruct` | All agent responses, meal plan notes, food feedback |
| `generate_text_async()` | `ibm/granite-3-8b-instruct` | Async agent calls |
| `stream_text()` | `ibm/granite-3-8b-instruct` | Streaming chat endpoint |
| `get_embedding()` | `ibm/slate-125m-english-rtrvr` | RAG document embeddings |

### Configuration

```env
IBM_WATSONX_API_KEY=your_api_key
IBM_WATSONX_PROJECT_ID=your_project_id
IBM_WATSONX_URL=https://us-south.ml.cloud.ibm.com
IBM_GRANITE_MODEL_ID=ibm/granite-3-8b-instruct
```

### SDK Used
```
ibm-watsonx-ai==1.0.10
```

### Fallback Behavior
When credentials are absent:
- Text generation → `[DEMO MODE]` message with clear label
- Embeddings → `sentence-transformers/all-MiniLM-L6-v2` local model
- All nutritional calculations still run deterministically

---

## IBM Cloudant

**Client:** [`backend/app/db/cloudant_client.py`](../backend/app/db/cloudant_client.py)

### Authentication
- IBM Cloud IAM API key via `ibmcloudant` SDK
- `IAMAuthenticator(api_key)` → `CloudantV1`

### Collections / Databases

| Database | Documents | Purpose |
|----------|-----------|---------|
| `nutrimind_users` | User profiles | Stores name, metrics, goals, allergies |
| `nutrimind_meals` | Meal logs | Per-meal food items and nutrition totals |
| `nutrimind_diet_plans` | Generated plans | AI-generated multi-day meal plans |
| `nutrimind_chats` | Chat history | Conversation messages and agent metadata |

### API Operations Used
- `post_document` — create
- `get_document` — read by ID
- `put_document` — update
- `post_find` — query with selector
- `post_all_docs` — list all documents
- `delete_document` — delete

### Configuration

```env
CLOUDANT_URL=https://your-instance.cloudantnosqldb.appdomain.cloud
CLOUDANT_APIKEY=your_cloudant_api_key
```

### Fallback Behavior
When credentials are absent, all operations use a **local JSON file store** at `./data/local_db/`. Data persists across restarts. Zero configuration required for development.

---

## Testing IBM Integrations

### Test Granite connection
```python
from app.core.granite_client import generate_text, get_integration_status
status = get_integration_status()
print(status)  # shows watsonx_configured, demo_mode, etc.

# Test real call (requires credentials)
response = generate_text("What is the protein content of paneer?")
print(response)
```

### Test Cloudant connection
```python
from app.db.cloudant_client import get_db_status, create_document, get_document
status = get_db_status()
print(status)  # shows using_cloudant, local_fallback, etc.
```

### Test RAG pipeline
```bash
# Ingest documents
python -m app.rag.ingest

# Then query
python -c "from app.rag.retriever import retrieve_nutrition_context; print(retrieve_nutrition_context('protein in dal'))"
```

---

## Endpoints Calling IBM Services

| Endpoint | IBM Service Called |
|----------|-------------------|
| `POST /api/chat` | IBM Granite (all agents) |
| `POST /api/chat/stream` | IBM Granite (streaming) |
| `POST /api/diet/generate` | IBM Granite (plan notes) |
| `POST /api/food/analyze` | IBM Granite (food parsing fallback) |
| `POST /api/users` | IBM Cloudant (user storage) |
| `POST /api/meals` | IBM Cloudant (meal storage) |
| `GET /api/dashboard` | IBM Cloudant (meal retrieval) |
| `GET /api/health/insights` | IBM Cloudant (meal history) |
| All RAG retrievals | IBM Granite Embedding (slate-125m) |
