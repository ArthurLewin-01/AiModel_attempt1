"""Semantic matching with Gemini: embeddings for retrieval, an LLM to re-rank and explain."""
import hashlib, json, math, os
from pathlib import Path
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parent.parent
ITEMS = json.loads((ROOT / "data/found_items.json").read_text(encoding="utf-8"))
CACHE = ROOT / "data/.embeddings_cache.json"
EMBED_MODEL = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")
CHAT_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
_client = None


def client():
    global _client
    if _client is None:
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY is not set. Copy .env.example to .env and add your key.")
        _client = genai.Client(api_key=key)
    return _client


def item_text(i):
    return f"{i['name']}. {i['description']} Category: {i['category']}. Found at {i['location']}."


def _h(i):
    return hashlib.md5(item_text(i).encode()).hexdigest()


def embed(texts, task):
    res = client().models.embed_content(
        model=EMBED_MODEL, contents=texts, config=types.EmbedContentConfig(task_type=task))
    return [e.values for e in res.embeddings]


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def item_vectors():
    """Embed the found-items database once and cache it on disk."""
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    missing = [i for i in ITEMS if _h(i) not in cache]
    if missing:
        for i, v in zip(missing, embed([item_text(i) for i in missing], "RETRIEVAL_DOCUMENT")):
            cache[_h(i)] = v
        CACHE.write_text(json.dumps(cache))
    return [cache[_h(i)] for i in ITEMS]


def describe_photo(data: bytes, mime: str) -> str:
    res = client().models.generate_content(
        model=CHAT_MODEL,
        contents=[types.Part.from_bytes(data=data, mime_type=mime),
                  "Describe this lost item in two factual sentences: object type, colour, brand, material, "
                  "size and any distinctive marks. No speculation."])
    return (res.text or "").strip()


def rerank(query, candidates):
    """Ask Gemini to judge each shortlisted item and say why. Returns {id: (confidence, reason)}."""
    listing = "\n".join(f"id={c['id']}: {item_text(c)}" for c in candidates)
    prompt = (f"A student lost this item: \"{query}\"\n\nFound items:\n{listing}\n\n"
              "For every id, rate from 0-100 how likely it is the same item. Synonyms count "
              "('dark laptop bag' can match 'black backpack' only if other details fit). Give a one-sentence "
              "reason that mentions matching or conflicting details. "
              "Return a JSON list of {\"id\": int, \"confidence\": int, \"reason\": str}.")
    res = client().models.generate_content(
        model=CHAT_MODEL, contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.1))
    return {r["id"]: (int(r["confidence"]), r["reason"]) for r in json.loads(res.text)}


def search(query: str, image: bytes | None = None, mime: str = "image/jpeg", top_k: int = 5):
    photo_desc = describe_photo(image, mime) if image else ""
    full_query = " ".join(p for p in [query.strip(), photo_desc] if p)
    if not full_query:
        raise ValueError("Describe the item or upload a photo.")

    qv = embed([full_query], "RETRIEVAL_QUERY")[0]
    scored = sorted(((cosine(qv, v), i) for v, i in zip(item_vectors(), ITEMS)), key=lambda t: -t[0])[:top_k]

    try:
        judged = rerank(full_query, [i for _, i in scored])
    except Exception:  # fall back to pure embedding similarity
        judged = {}

    results = []
    for sim, item in scored:
        conf, reason = judged.get(item["id"], (None, None))
        results.append({**item, "similarity": round(sim, 3),
                        "confidence": conf if conf is not None else max(0, min(100, round((sim - 0.4) / 0.4 * 100))),
                        "reason": reason or "Ranked by semantic similarity to your description."})
    results.sort(key=lambda r: -r["confidence"])
    return {"query": full_query, "photo_description": photo_desc, "results": results}
