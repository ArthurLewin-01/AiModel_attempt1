# Campus Lost & Found (Gemini-powered)

Flask application for reporting lost/found items, user accounts, admin moderation and matching.
When `GEMINI_API_KEY` is configured, matching uses Gemini `gemini-embedding-001` embeddings to add semantic similarity to the existing text, location and optional image matching. If Gemini is temporarily unavailable, the existing local matching algorithm remains available and logs the API failure.

## Deploy on Render

Create a **Web Service** connected to this GitHub repository.

- Root Directory: leave blank (the app files are at repository root)
- Runtime: Python 3
- Build Command: `pip install -r requirements.txt`
- Start Command: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120`

Add these Environment Variables in Render:

- `GEMINI_API_KEY`: your Gemini API key (secret; never commit it)
- `GEMINI_EMBED_MODEL`: `gemini-embedding-001`
- `SECRET_KEY`: a long random secret
- `ADMIN_EMAIL`: email address for the initial administrator (optional; default `admin@gmail.com`)
- `ADMIN_PASSWORD`: strong password for the initial administrator (optional; default `Admin123`; change this before deployment)

The database is initialized automatically when the app starts. SQLite files and uploaded images on Render's ordinary ephemeral filesystem can be lost when the service restarts or redeploys. For persistent production data, attach a Render persistent disk at an appropriate path and configure a persistent database/storage service before relying on it.

## Local run

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Windows PowerShell: Copy-Item .env.example .env
# Add your real GEMINI_API_KEY and a strong SECRET_KEY to .env
python app.py
```

Open http://127.0.0.1:5000.
