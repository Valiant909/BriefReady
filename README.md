# BriefReady
### Clear requirements. Better projects.

BriefReady is an AI-assisted project requirement analysis tool designed to turn unclear client requests into structured project briefs.

## Problem
Client requests are often incomplete or ambiguous. Missing requirements can lead to misunderstandings, scope changes, and rework.

## Solution
BriefReady helps users review a client request and organize the information into:
- Confirmed requirements
- Unclear requirements
- Missing information
- Clarification questions
- Actionable project checklist

## Core Workflow
1. Enter a client project request.
2. Submit the request for analysis.
3. Review identified requirements.
4. Check missing information and clarification questions.
5. Review and edit the generated project brief.
6. Copy or download the result.

## Technology Stack
- Frontend: HTML, CSS, JavaScript
- Backend: Python, FastAPI
- API validation: Pydantic
- Development server: Uvicorn
- Optional AI integration: Gemini API

## Project Structure
```text
BriefReady/
├── backend/
│   ├── main.py
│   └── requirements.txt
├── frontend/
│   └── index.html
├── .gitignore
└── README.md
```

## Run Locally

### 1. Install dependencies
```powershell
python -m pip install -r backend/requirements.txt
```

### 2. Start the backend
```powershell
python -m uvicorn main:app --reload --app-dir backend
```

### 3. Open the frontend
Open `frontend/index.html` using VS Code Live Server.

Backend API documentation:
`http://127.0.0.1:8000/docs`

## Current Limitations
- Rule-based fallback may not understand every complex sentence or negation.
- AI-powered analysis depends on optional model configuration.
- Public deployment status must be verified separately.
- This prototype does not process payments or manage real client accounts.

## Planned Round 3 Improvements
1. Context-aware requirement extraction, including negation and contradictory statements.
2. Requirement conflict and dependency detection.
3. Intelligent project planning with task breakdowns, milestones, effort estimates, and risk notes.

## Repository
https://github.com/Valiant909/BriefReady

**Project status:** Working local prototype. Public deployment pending verification.