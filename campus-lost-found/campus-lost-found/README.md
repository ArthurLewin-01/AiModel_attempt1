# Campus Lost & Found Assistant

A lost-and-found portal that matches a person's description (and an optional photo) to found items by **meaning**, not keywords. "Black backpack" finds "dark laptop bag".

## How it works

1. **Embed**: every found item is turned into a vector with Gemini embeddings (`gemini-embedding-001`) and cached in `data/.embeddings_cache.json`.
2. **Photo to text**: if a photo is uploaded, a Gemini vision model describes it and the description is merged into the query.
3. **Retrieve**: the query is embedded and the top 5 items are chosen by cosine similarity.
4. **Re-rank and explain**: Gemini scores each shortlisted item 0-100 and writes a one-line reason. If this step fails, the app falls back to similarity scores.

## Run it

```bash
git clone <your-repo-url> && cd campus-lost-found
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                # then paste your GEMINI_API_KEY
uvicorn app.main:app --reload
```

Open http://localhost:8000.

## Project layout

```
app/matcher.py        embeddings, photo description, ranking
app/main.py           FastAPI routes (/api/items, /api/search)
data/found_items.json sample found-items database (edit freely)
static/index.html     the UI
```

## Notes

- The API key stays on the server in `.env`, which is git-ignored. Never commit it.
- Model names can be changed with `GEMINI_MODEL` and `GEMINI_EMBED_MODEL` if Google retires one.
- To scale beyond a few hundred items, swap the in-memory cosine search for a vector store such as FAISS or pgvector.

## Ideas to extend

Add a "report a found item" form, email alerts when a new match appears, and a staff view to mark items as claimed.
