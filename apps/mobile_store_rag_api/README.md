# Mobile Store RAG API

A modular FastAPI application that retrieves mobile product records from MongoDB, embeds them with FastEmbed, stores vectors in FAISS, and generates grounded answers with OpenAI.

## Project structure

```text
mobile_store_rag_api/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── documents.py
│   ├── embeddings.py
│   ├── guardrails.py
│   ├── main.py
│   ├── mongodb.py
│   ├── rag_service.py
│   └── vector_store.py
├── .dockerignore
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## 1. Configure environment

Copy `.env.example` to `.env` and set:
- `MONGODB_URI`
- `OPENAI_API_KEY`
- Strong, different values for `REQUEST_API_KEY` and `ADMIN_API_KEY`

Keep `.env` out of source control. Do not put real credentials in the Docker image.

## 2. Run locally

Use Python 3.12:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

On first startup, the app downloads the FastEmbed model, reads MongoDB records, and builds the FAISS index if one does not exist.

Open:
- API docs: `http://localhost:8000/docs`
- Health: `http://localhost:8000/health`

## 3. Run with Docker

```bash
cp .env.example .env
# Edit .env and enter your credentials
docker compose up --build -d
docker compose logs -f
```

The Compose file persists the embedding model cache and FAISS index in named volumes. The model is downloaded at first startup, not baked into the image.

## 4. Ask a question

```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: replace_with_a_long_random_api_key" \
  -d '{"question":"Which phones have 8GB RAM and cost less than 30000?"}'
```

Example response:

```json
{
  "answer": "Based on the mobile database ...",
  "sources": [
    {
      "brand": "Example",
      "model": "Example Model",
      "price": 24999
    }
  ]
}
```

## 5. Rebuild the index after MongoDB data changes

```bash
curl -X POST "http://localhost:8000/api/v1/admin/reindex" \
  -H "X-Admin-API-Key: replace_with_a_different_long_random_admin_key"
```

Reindexing replaces the in-memory FAISS store and saves the new index to the persistent volume.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Readiness status |
| POST | `/api/v1/ask` | Ask a mobile product question |
| POST | `/api/v1/admin/reindex` | Rebuild index from MongoDB |

## Guardrails included

- Request schema and question-length validation.
- Basic prompt-injection phrase rejection.
- System instructions treat retrieved product text as untrusted data, not instructions.
- Answers are constrained to retrieved product records.
- Explicit fallback for unavailable facts and out-of-domain questions.
- Context size limit.
- Optional API-key protection for question and admin endpoints.
- API errors do not expose stack traces or provider internals.

These are application-level safeguards, not a guarantee against all prompt injection or hallucinations. Add rate limiting, monitoring, TLS termination, and stronger identity management before exposing the API publicly.

## Operational notes

- FAISS indexes are tied to the embedding model. If `EMBEDDING_MODEL` changes, delete the old vector-store volume/index and rebuild it.
- The FAISS loader uses pickle deserialization. Only load an index created by this trusted application; never accept uploaded index files from users.
- `langchain-community` currently supplies the FAISS wrapper used here and may emit a deprecation warning. The warning does not prevent this app from running. A future migration can replace this wrapper with direct FAISS calls or a supported standalone integration.
- The API uses synchronous MongoDB, FAISS, and OpenAI clients in synchronous FastAPI routes. For higher concurrency, add worker/process scaling and request timeouts.
