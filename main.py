import json
import os
import re
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv()

APP_TITLE = "BriefReady"
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

app = FastAPI(
    title=APP_TITLE,
    description="Turns rough project requests into evidence-linked project briefs.",
    version="1.0.0",
)

# Local-development setting. Before public deployment, replace "*" with
# the exact frontend origin(s), such as ["https://your-site.example"].
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ProjectRequest(BaseModel):
    request: str = Field(min_length=10, max_length=12000)


def _clean_string(value: Any, limit: int = 500) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip()[:limit]


def _as_string_list(value: Any, limit: int = 20) -> list[str]:
    if not isinstance(value, list):
        return []
    result = []
    for item in value[:limit]:
        cleaned = _clean_string(item)
        if cleaned and cleaned not in result:
            result.append(cleaned)
    return result


def _fallback_analysis(original: str) -> dict:
    """
    Transparent local fallback. It only confirms features that are explicitly
    mentioned positively and attaches the exact matching text as evidence.
    It is intentionally conservative and is not an AI model.
    """
    text = original.lower()

    feature_rules = [
        {
            "patterns": [r"\bonline payment(s)?\b", r"\bpayment gateway\b", r"\bpay online\b"],
            "requirement": "Online payment is required.",
            "question": "Which payment methods or payment gateway should be supported?",
            "deliverable": "Online payment integration",
        },
        {
            "patterns": [r"\bdelivery tracking\b", r"\border tracking\b", r"\btrack (my |the )?order(s)?\b"],
            "requirement": "Order or delivery tracking is required.",
            "question": "What delivery or logistics service should provide tracking updates?",
            "deliverable": "Order and delivery tracking",
        },
        {
            "patterns": [r"\buser login\b", r"\blogin\b", r"\bsign[ -]?in\b", r"\bauthentication\b", r"\buser account(s)?\b"],
            "requirement": "User authentication or accounts are required.",
            "question": "What sign-in methods and account roles are required?",
            "deliverable": "User authentication",
        },
        {
            "patterns": [r"\bproduct catalog(ue)?\b", r"\bproduct listing(s)?\b", r"\bdisplay products\b"],
            "requirement": "A product catalogue or product listings are required.",
            "question": "What product details, categories, and filters should be included?",
            "deliverable": "Product catalogue",
        },
        {
            "patterns": [r"\badmin dashboard\b", r"\badministrator dashboard\b", r"\badmin panel\b"],
            "requirement": "An admin dashboard or panel is required.",
            "question": "Which tasks should administrators be able to manage?",
            "deliverable": "Admin dashboard",
        },
        {
            "patterns": [r"\bsearch\b", r"\bsearch bar\b", r"\bsearch functionality\b"],
            "requirement": "Search functionality is required.",
            "question": "Which fields should users be able to search?",
            "deliverable": "Search functionality",
        },
        {
            "patterns": [r"\bnotification(s)?\b", r"\bemail alert(s)?\b", r"\bsms alert(s)?\b"],
            "requirement": "Notifications or alerts are required.",
            "question": "Should notifications be sent by email, SMS, in-app messages, or a combination?",
            "deliverable": "Notification system",
        },
        {
            "patterns": [r"\banalytics\b", r"\breporting\b", r"\banalytics dashboard\b"],
            "requirement": "Analytics or reporting is required.",
            "question": "Which metrics and reports should be available?",
            "deliverable": "Analytics and reporting",
        },
        {
            "patterns": [r"\bmobile app\b", r"\bandroid app\b", r"\bios app\b"],
            "requirement": "A mobile application is required.",
            "question": "Which platforms are in scope: Android, iOS, or both?",
            "deliverable": "Mobile application",
        },
        {
            "patterns": [r"\bwebsite\b", r"\bweb app\b", r"\bweb application\b", r"\be-commerce\b", r"\becommerce\b"],
            "requirement": "A website or web application is required.",
            "question": "Which pages and user journeys must the website include?",
            "deliverable": "Website or web application",
        },
    ]

    confirmed = []
    unclear = []
    missing = []
    questions = []
    deliverables = []

    for rule in feature_rules:
        match = None
        for pattern in rule["patterns"]:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                break
        if not match:
            continue

        # Inspect a small context window for clear negation. Do not turn
        # "no online payment" into a confirmed payment requirement.
        start = max(0, match.start() - 45)
        context = text[start:match.end()]
        negative = re.search(
            r"\b(no|not|don't|do not|doesn't|does not|without|exclude|excluding|"
            r"not required|not needed|isn't|is not)\b",
            context,
            flags=re.IGNORECASE,
        )

        evidence = original[match.start():match.end()]
        if negative:
            unclear.append(
                f"{rule['requirement']} The request appears to exclude or negate it; confirm the intended scope."
            )
            questions.append(
                f"Please confirm whether this feature should be excluded: {evidence}."
            )
        else:
            confirmed.append(
                {
                    "requirement": rule["requirement"],
                    "evidence": evidence,
                }
            )
            questions.append(rule["question"])
            if rule["deliverable"] not in deliverables:
                deliverables.append(rule["deliverable"])

    if not confirmed and not unclear:
        unclear.append(
            "The request does not clearly specify enough individual features to confirm requirements."
        )
        questions.append(
            "What are the main features and user actions the product must support?"
        )

    # Keep the fallback honest: these are common project details to clarify,
    # not requirements that the client has already asked for.
    missing.extend(
        [
            "Target users and user roles are not fully specified.",
            "Timeline and delivery milestones are not specified.",
            "Budget or cost constraints are not specified.",
            "Acceptance criteria and success measures are not specified.",
        ]
    )

    if not deliverables:
        deliverables = ["Requirements clarification", "Project scope document"]

    return {
        "original_request": original,
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
        "clarification_questions": list(dict.fromkeys(questions)),
        "deliverables_checklist": deliverables,
        "analysis_mode": "rules_fallback",
        "notice": "Basic rule-based analysis was used. Review the result; it may miss context.",
    }


def _gemini_analysis(original: str) -> dict:
    try:
        from google import genai

        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = f"""
You are BriefReady, a careful requirements analyst. Analyze the client's project
request and return ONLY valid JSON. Never invent a requirement. Only place a
requirement in confirmed when the client explicitly asks for it. Every confirmed
item must include an exact, contiguous quotation copied from the request in
'evidence'. If a feature is negated, excluded, or ambiguous, do not confirm it.
Separate unclear items from missing details. Missing means useful project
information that the request does not provide; do not imply it was requested.

Return this exact JSON shape:
{{
  "confirmed": [{{"requirement": "short plain-language requirement", "evidence": "exact quote"}}],
  "unclear": ["ambiguous or contradictory item"],
  "missing": ["important unspecified detail"],
  "clarification_questions": ["specific question for the client"],
  "deliverables_checklist": ["proposed deliverable grounded in the request"]
}}

Keep lists concise and practical. Do not add markdown or extra keys.

CLIENT REQUEST:
{original}
"""
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )
        parsed = json.loads(response.text or "{}")

        # Validate evidence against the original text. Drop any "confirmed"
        # claim whose evidence is not an exact quotation.
        confirmed = []
        for item in parsed.get("confirmed", [])[:30]:
            if not isinstance(item, dict):
                continue
            requirement = _clean_string(item.get("requirement"))
            evidence = _clean_string(item.get("evidence"), 300)
            if requirement and evidence and evidence in original:
                confirmed.append(
                    {"requirement": requirement, "evidence": evidence}
                )

        return {
            "original_request": original,
            "confirmed": confirmed,
            "unclear": _as_string_list(parsed.get("unclear")),
            "missing": _as_string_list(parsed.get("missing")),
            "clarification_questions": _as_string_list(
                parsed.get("clarification_questions")
            ),
            "deliverables_checklist": _as_string_list(
                parsed.get("deliverables_checklist")
            ),
            "analysis_mode": "gemini_ai",
            "notice": "AI-generated analysis. Review the scope and confirm it with the client.",
        }
    except Exception:
        # Do not expose API keys or raw provider errors to the browser.
        return _fallback_analysis(original)


@app.get("/")
def home():
    return {
        "message": "BriefReady API is running.",
        "docs": "/docs",
        "health": "/api/health",
    }


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": APP_TITLE,
        "ai_configured": bool(GEMINI_API_KEY),
        "model": GEMINI_MODEL if GEMINI_API_KEY else None,
    }


@app.post("/api/analyze")
def analyze_project(data: ProjectRequest):
    original = data.request.strip()
    if len(original) < 10:
        raise HTTPException(
            status_code=422,
            detail="Please enter a project request with at least 10 characters.",
        )

    if GEMINI_API_KEY:
        result = _gemini_analysis(original)
    else:
        result = _fallback_analysis(original)

    return result
