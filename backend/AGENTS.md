FastAPI backend serving static files at / and API routes at /api/*.

- main.py: Single-file FastAPI app with health check and OpenRouter test endpoint
- static/: Directory for static HTML (hello world placeholder, will be replaced by built Next.js site)
- Uses uv for package management (pyproject.toml)
- Loads .env from project root for OPENROUTER_API_KEY
