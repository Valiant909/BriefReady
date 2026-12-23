# BriefReady

BriefReady turns a client's rough project request into a structured project brief. It separates confirmed requirements, unclear points, and missing project information, and provides clarification questions and a deliverables checklist.

## Project structure

```text
BriefReady/
  backend/
    main.py
    requirements.txt
    .env.example
  frontend/
    index.html
  .gitignore
  README.md
```

## Requirements

- Python 3.10 or newer
- A modern web browser
- Optional: a Google Gemini API key for AI-based analysis

## Run locally on Windows (PowerShell)

Open PowerShell in the `BriefReady` project folder, then run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --app-dir backend
```

Open `frontend/index.html` with VS Code Live Server (or another local static server). The frontend currently sends requests to `http://127.0.0.1:8000/api/analyze`, so the backend must be running on that address.

API documentation: http://127.0.0.1:8000/docs
Health check: http://127.0.0.1:8000/api/health

## Optional Gemini setup

Copy `backend/.env.example` to `backend/.env` and add your Gemini API key locally. Never commit `.env` or share it in a public repository. If no key is configured, BriefReady uses its rule-based fallback. The fallback is not an AI model and may miss context.

## API

- `GET /` — API status and documentation paths
- `GET /api/health` — health status and whether Gemini is configured
- `POST /api/analyze` — analyzes JSON shaped as `{ "request": "..." }`

The request text must contain at least 10 characters and no more than 12,000 characters.

## Current limitations

- The rule-based fallback recognizes a limited set of explicitly mentioned features; it is not a full natural-language requirements engine.
- Negation and complex sentence context can still be misclassified and must be reviewed by a human.
- The frontend API URL is configured for local development. A deployed version needs the deployed backend URL and restricted CORS origins.
- This is a prototype; do not enter passwords, payment credentials, or confidential client information.

## Security note

The repository intentionally excludes `.env`, virtual environments, Python caches, and compiled files. Keep API keys only in local environment files or secure deployment secrets.
