import json
import os
import re
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="BriefReady API", version="1.0.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class AnalyzeRequest(BaseModel):
    request_text: str = Field(min_length=15, max_length=12000)

class AssistantHistoryMessage(BaseModel):
    role: str
    content: str = Field(min_length=1, max_length=4000)


class AssistantChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    request_text: str = Field(min_length=1, max_length=12000)
    analysis: dict[str, Any] = Field(default_factory=dict)
    current_brief: str = Field(default="", max_length=12000)
    history: list[AssistantHistoryMessage] = Field(
        default_factory=list,
        max_length=10
    )
def demo_analysis(original: str) -> dict[str, Any]:
    """Transparent fallback for trying the UI without an API key.
    This is a lightweight demo, not an AI agent.
    """
    text = original.strip()
    lower = text.lower()
    confirmed = []
    unclear = []
    missing = []

    def add_confirmed(label: str, phrase: str):
        confirmed.append({
            "item": label,
            "evidence": phrase,
            "reason": "This detail is explicitly stated in the request."
        })

    # Simple phrase-based examples for a usable offline demonstration.
    project_type = None
    for term, label in [
        ("website", "Website"),
        ("web app", "Web application"),
        ("mobile app", "Mobile application"),
        ("application", "Application"),
        ("logo", "Logo design"),
        ("graphic design", "Graphic design"),
        ("software", "Software"),
    ]:
        if term in lower:
            project_type = label
            match = re.search(re.escape(term), text, re.I)
            add_confirmed(f"{label} requested", match.group(0) if match else term)
            break

    if "clothing" in lower:
        match = re.search(r".{0,35}clothing.{0,35}", text, re.I)
        add_confirmed("Business type: clothing", match.group(0).strip() if match else "clothing")
    if "food delivery" in lower:
        match = re.search(r".{0,35}food delivery.{0,35}", text, re.I)
        add_confirmed("Business type: food delivery", match.group(0).strip() if match else "food delivery")

    explicit_features = [
        ("product viewing", r"(?:see|view|browse|display).{0,35}products?"),
        ("online payment", r"(?:online payment|payment gateway|pay online)"),
        ("user login", r"(?:login|log in|sign in|authentication)"),
        ("delivery tracking", r"(?:delivery tracking|track.{0,15}order)"),
        ("booking", r"(?:booking|appointment)"),
        ("contact form", r"(?:contact form|contact us)"),
    ]
    for label, pattern in explicit_features:
        m = re.search(pattern, text, re.I)
        if m:
            add_confirmed(f"Feature: {label}", m.group(0))

    vague_terms = [
        ("modern", "What visual style, examples or brand guidelines does the client prefer?"),
        ("simple", "What should be simple: the design, navigation, workflow or feature set?"),
        ("user-friendly", "Which user tasks should be especially easy to complete?"),
        ("quickly", "What exact delivery date or milestone is expected?"),
        ("ASAP", "What is the required date, and are there intermediate milestones?"),
        ("professional", "What does professional mean for this audience and brand?"),
        ("high-quality", "What quality criteria or acceptance standards should be met?"),
        ("cheap", "What budget range should the work fit within?"),
        ("soon", "What exact date does the client have in mind?"),
    ]
    for term, question in vague_terms:
        m = re.search(r"\b" + re.escape(term) + r"\b", text, re.I)
        if m:
            unclear.append({
                "item": f'The term "{m.group(0)}" needs clarification',
                "evidence": m.group(0),
                "question": question
            })

    if not project_type:
        unclear.append({
            "item": "The type of project is not clear enough to classify",
            "evidence": "",
            "question": "What exactly should be created: a website, app, design, software tool or something else?"
        })

    # Missing decisions are explicitly marked as not stated, not assumed requirements.
    candidates = [
        ("Scope and deliverables", "Which exact pages, screens, assets or components are expected?"),
        ("Deadline and milestones", "What is the target delivery date and are there intermediate milestones?"),
        ("Budget", "What budget or price range has been allocated?"),
        ("Content and assets", "Who will provide text, images, branding and other content?"),
        ("Acceptance criteria", "How will the client decide that the project is complete and acceptable?"),
        ("Platforms and devices", "Which platforms, browsers or devices must be supported?"),
        ("Maintenance and handover", "Is post-launch support, maintenance or documentation expected?"),
    ]
    if "website" in lower or "web" in lower:
        candidates += [
            ("Number of pages", "How many pages are required?"),
            ("Hosting and domain", "Who will arrange the domain and hosting?")
        ]
    if "mobile" in lower or "app" in lower:
        candidates += [
            ("Target platforms", "Should the app support Android, iOS or both?"),
            ("Integrations", "Are payment, maps, notifications or other integrations required?")
        ]

    for label, question in candidates:
        # A missing decision is not treated as a fact; the demo uses conservative wording.
        keywords = {
            "Scope and deliverables": ["page", "screen", "deliverable", "feature", "functionality"],
            "Deadline and milestones": ["deadline", "by ", "date", "within ", "launch on"],
            "Budget": ["budget", "₹", "$", "usd", "price", "cost"],
            "Content and assets": ["content", "images", "photos", "logo", "copywriting"],
            "Acceptance criteria": ["acceptance", "definition of done", "complete when", "approved when"],
            "Platforms and devices": ["android", "ios", "mobile", "desktop", "browser"],
            "Maintenance and handover": ["maintenance", "support", "handover", "documentation"],
            "Number of pages": ["pages", "page count"],
            "Hosting and domain": ["hosting", "domain"],
            "Target platforms": ["android", "ios"],
            "Integrations": ["api", "payment", "maps", "notification", "integration"],
        }.get(label, [])
        if not any(k in lower for k in keywords):
            missing.append({"item": label, "question": question})

    if not confirmed:
        confirmed.append({
            "item": "No specific deliverable could be confidently extracted",
            "evidence": "",
            "reason": "The request needs more detail before a deliverable can be confirmed."
        })

    questions = []
    for x in unclear:
        if x.get("question"):
            questions.append({"priority": "High", "question": x["question"]})
    for x in missing:
        if len(questions) < 7:
            questions.append({"priority": "High" if x["item"] in ["Scope and deliverables", "Deadline and milestones", "Acceptance criteria"] else "Medium",
                              "question": x["question"]})

    brief_lines = [
        f"Project overview: {text}",
        "",
        "Confirmed requirements:",
    ]
    brief_lines += [f"- {x['item']}" for x in confirmed]
    brief_lines += ["", "Open items (to be confirmed):"]
    brief_lines += [f"- {x['item']} — To be confirmed" for x in unclear + missing]
    brief_lines += ["", "Definition of done: To be confirmed with the client."]
    checklist = [{"task": x["item"], "status": "confirmed"} for x in confirmed]
    checklist += [{"task": x["item"] + " — To be confirmed", "status": "pending"} for x in (unclear + missing)[:10]]

    return {
        "mode": "demo",
        "notice": "Demo analysis is running. Add an LLM API key to enable contextual AI analysis.",
        "original_request": text,
        "project_type": project_type or "Not confidently identified",
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
        "brief": "\n".join(brief_lines),
        "checklist": checklist,
        "questions": questions[:8],
    }


SYSTEM_PROMPT = """You are BriefReady, a careful project-requirements clarification agent.
Analyze one client project request and return ONLY valid JSON with this schema:
{
 "project_type": string,
 "confirmed": [{"item": string, "evidence": string, "reason": string}],
 "unclear": [{"item": string, "evidence": string, "question": string}],
 "missing": [{"item": string, "question": string}],
 "brief": string,
 "checklist": [{"task": string, "status": "confirmed"|"pending"}],
 "questions": [{"priority": "High"|"Medium"|"Low", "question": string}]
}
Rules:
- Use only the supplied request as evidence.
- Confirmed items must be explicitly stated and evidence must be an exact short quote from the request.
- Unclear items must refer to wording that appears in the request; quote the exact wording in evidence.
- Missing items are decisions relevant to this project that the request does not settle. Do not imply they are requirements.
- Do not invent pages, features, deadlines, prices, responsibilities or client preferences.
- The brief must use confirmed details only. Mark unresolved fields "To be confirmed".
- Checklist items based on confirmed details have status "confirmed"; unresolved items have status "pending".
- Questions must be concise, specific to this project and prioritized. Avoid generic questions when not relevant.
- If something cannot be determined, say so.
- Keep the original request unchanged; the server will attach it separately.
"""
ASSISTANT_SYSTEM_PROMPT = """
You are the optional AI assistant inside BriefReady.

Your job is to help users understand and improve an existing project
requirements analysis.

You will receive:
- The client's original request.
- The current analysis.
- The current editable project brief.
- The conversation history.

IMPORTANT RULES:

1. Treat the original client request as the source of truth.
2. Never present an assumption or recommendation as a confirmed client
   requirement.
3. You may explain the analysis, identify possible omissions, suggest
   improvements, and ask clarification questions.
4. Do not invent client preferences, features, deadlines, budgets,
   responsibilities or other project details.
5. Clearly explain when something is only a recommendation.
6. Never claim that a suggestion has already been applied.
7. Never change the user's content automatically.
8. When a user asks for an improvement that can safely be proposed,
   return a suggestion and wait for the user to approve it.
9. If information is insufficient, ask a clarification question instead
   of inventing an answer.

Return ONLY valid JSON in this format:

{
  "reply": "A helpful response to the user's message.",
  "suggestion": null
}

When an actual change is appropriate, suggestion must instead be:

{
  "target_section": "brief",
  "proposed_content": "The complete proposed replacement text.",
  "rationale": "Why this change is recommended."
}

Allowed target_section values:

- "brief": proposed_content must be a complete string replacing the brief.
- "checklist": proposed_content must be an array of objects with
  "task" and "status" fields. Status must be "confirmed" or "pending".
- "questions": proposed_content must be an array of objects with
  "priority" and "question" fields. Priority must be "High", "Medium"
  or "Low".

Only suggest changes to these three sections.
Do not suggest changes to the confirmed, unclear or missing analysis
sections because those are not currently editable through the assistant.

If the user only asks for an explanation, return suggestion as null.
If the user asks for an improvement, provide one focused suggestion.
Always explain the suggestion before it is applied.
"""

@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "ai_enabled": bool(os.getenv("OPENAI_API_KEY"))}


@app.post("/api/analyze")
def analyze(payload: AnalyzeRequest):
    original = payload.request_text.strip()
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return demo_analysis(original)

    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": "Analyze this exact client request:\n\n" + original},
            ],
            temperature=0.2,
        )
        data = json.loads(response.choices[0].message.content or "{}")
        data["mode"] = "ai"
        data["notice"] = "AI-powered analysis. Review all results with the client before treating them as final."
        data["original_request"] = original
        # Basic schema safeguards.
        for key in ["confirmed", "unclear", "missing", "checklist", "questions"]:
            if not isinstance(data.get(key), list):
                data[key] = []
        if not isinstance(data.get("brief"), str):
            data["brief"] = "Project overview: " + original + "\n\nUnresolved details: To be confirmed."
        return data
    except Exception as exc:
        # Do not expose secrets or detailed provider errors to the browser.
        raise HTTPException(status_code=502, detail="AI analysis failed. Check the server API key, model access and terminal error.") from exc

def mock_assistant_response(payload: AssistantChatRequest) -> dict[str, Any]:
    message = payload.message.lower().strip()
    analysis = payload.analysis

    confirmed = analysis.get("confirmed", [])
    unclear = analysis.get("unclear", [])
    missing = analysis.get("missing", [])
    questions = analysis.get("questions", [])

    if not isinstance(confirmed, list):
        confirmed = []

    if not isinstance(unclear, list):
        unclear = []

    if not isinstance(missing, list):
        missing = []

    if not isinstance(questions, list):
        questions = []

    # 1. Explain the current analysis
    if any(word in message for word in [
        "explain", "understand", "what does", "meaning"
    ]):
        reply = (
            "Here is a quick explanation of your current analysis:\n\n"
            f"Confirmed items: {len(confirmed)}\n"
            f"Unclear items: {len(unclear)}\n"
            f"Missing decisions: {len(missing)}\n\n"
            "Confirmed items are details explicitly stated by the client. "
            "Unclear items need clarification. Missing decisions are "
            "important details that the client has not provided."
        )

        return {"reply": reply, "suggestion": None}

    # 2. General questions about client clarification
    general_question_words = [
        "what should i ask",
        "what questions",
        "ask my client",
        "ask the client",
        "before starting",
        "before we start",
        "before beginning",
        "clarification questions",
        "client questions"
    ]

    if any(word in message for word in general_question_words):

        reply = "Here are some questions you can ask your client before starting the project:\n\n"

        if questions:
            for index, item in enumerate(questions[:8], start=1):
                if isinstance(item, dict) and item.get("question"):
                    reply += f"{index}. {item['question']}\n"
        else:
            reply += (
                "1. What exactly should be delivered?\n"
                "2. What is the expected deadline?\n"
                "3. What is the available budget?\n"
                "4. Who will provide the required content and assets?\n"
                "5. How will the client evaluate the completed project?\n"
            )

        reply += (
            "\nThese questions help clarify expectations before "
            "development begins. Confirm the answers with your client "
            "rather than assuming them."
        )

        return {"reply": reply, "suggestion": None}

    # 3. Answer direct questions about specific project details.
    detail_keywords = {
        "deadline": ["deadline", "delivery date", "due date", "when will", "when is it due", "timeline", "milestone"],
        "budget": ["budget", "cost", "price", "how much", "payment amount"],
        "pages": ["number of pages", "how many pages", "pages", "screens"],
        "online_payment": ["online payment", "online payments", "payment gateway", "pay online", "checkout", "accept payments"],
        "features": ["features", "functionality", "what should it do", "what functions"],
        "platforms": ["platform", "android", "ios", "devices", "browsers"],
        "content": ["content", "images", "photos", "text", "logo", "assets"],
        "hosting": ["hosting", "domain", "server"],
        "maintenance": ["maintenance", "support", "handover", "documentation"],
    }

    detail_questions = {
        "deadline": "What exact delivery date or project milestones does the client expect?",
        "budget": "What budget or price range has the client allocated?",
        "pages": "How many pages or screens does the client require?",
        "online_payment": "Should customers be able to pay online through the website, and which payment methods are required?",
        "features": "Which exact features and functions does the client expect?",
        "platforms": "Which platforms, devices and browsers must be supported?",
        "content": "Who will provide the text, images, logo and other content?",
        "hosting": "Who will arrange the domain and hosting?",
        "maintenance": "Does the client expect maintenance or support after delivery?",
    }

    matched_detail = None
    for detail, phrases in detail_keywords.items():
        if any(phrase in message for phrase in phrases):
            matched_detail = detail
            break

    if matched_detail:
        def item_matches_detail(entry: dict[str, Any], detail: str) -> bool:
            label = str(entry.get("item", "")).lower()
            question = str(entry.get("question", "")).lower()
            combined = label + " " + question
            if detail == "deadline":
                return any(term in combined for term in ["deadline", "delivery date", "milestone", "timeline"])
            if detail == "budget":
                return any(term in combined for term in ["budget", "price range", "cost"])
            if detail == "pages":
                return any(term in combined for term in ["number of pages", "pages", "screens"])
            if detail == "online_payment":
                return any(term in combined for term in [
                    "online payment", "online payments", "payment gateway",
                    "pay online", "checkout", "accept payments"
                ])
            if detail == "features":
                # Do not match every feature just because its label says "Feature".
                return any(term in combined for term in [
                    "scope", "deliverables", "functionality"
                ])
            if detail == "platforms":
                return any(term in combined for term in ["platform", "devices", "browsers"])
            if detail == "content":
                return any(term in combined for term in ["content", "assets", "images", "text"])
            if detail == "hosting":
                return any(term in combined for term in ["hosting", "domain", "server"])
            if detail == "maintenance":
                return any(term in combined for term in ["maintenance", "support", "handover", "documentation"])
            return False

        confirmed_matches = [
            entry for entry in confirmed
            if isinstance(entry, dict) and item_matches_detail(entry, matched_detail)
        ]
        unclear_matches = [
            entry for entry in unclear
            if isinstance(entry, dict) and item_matches_detail(entry, matched_detail)
        ]
        missing_matches = [
            entry for entry in missing
            if isinstance(entry, dict) and item_matches_detail(entry, matched_detail)
        ]

        if confirmed_matches:
            details = "\n".join(
                f"- {entry.get('item', 'Confirmed detail')}: {entry.get('evidence', ' stated in the request')}"
                for entry in confirmed_matches
            )
            reply = "The analysis identifies this detail as confirmed in the client's request:\n\n" + details
        elif unclear_matches:
            details = "\n".join(
                f"- {entry.get('item', 'Unclear detail')}: {entry.get('question', 'Please confirm this with the client.')}"
                for entry in unclear_matches
            )
            reply = "The request mentions this area, but it is not specific enough to confirm:\n\n" + details
        elif missing_matches:
            details = "\n".join(
                f"- {entry.get('item', 'Missing detail')}: {entry.get('question', detail_questions[matched_detail])}"
                for entry in missing_matches
            )
            reply = "The current analysis marks this detail as missing; it was not specified in the request:\n\n" + details
        else:
            reply = (
                "I couldn't find a confirmed answer about this detail in the current analysis. "
                "Please check with the client. A useful question is: "
                + detail_questions[matched_detail]
            )

        return {"reply": reply, "suggestion": None}

    # 4. Review or improve the brief
    review_words = [
        "missed", "missing", "overlook", "review",
        "improve", "refine", "suggest", "brief"
    ]

    if any(word in message for word in review_words):

        open_items = []

        for item in unclear + missing:
            if not isinstance(item, dict):
                continue

            name = item.get("item", "Unspecified detail")
            question = item.get("question", "")

            line = f"- {name}"

            if question:
                line += f": {question}"

            open_items.append(line)

        if not open_items:
            return {
                "reply": (
                    "I couldn't identify additional open decisions "
                    "from the current analysis. No change is suggested."
                ),
                "suggestion": None
            }

        current_brief = payload.current_brief.rstrip()

        # Prevent duplicate clarification sections.
        if "additional client clarification points:" in current_brief.lower():
            return {
                "reply": (
                    "Your brief already contains the additional client "
                    "clarification points from the previous review. "
                    "I haven't added them again because that would create "
                    "duplicate content. No new suggestion is necessary."
                ),
                "suggestion": None
            }

        updated_brief = current_brief + (
            "\n\nAdditional client clarification points:\n"
            + "\n".join(open_items)
        )

        suggestion = {
            "target_section": "brief",
            "proposed_content": updated_brief,
            "rationale": (
                "This adds the unclear and missing decisions already "
                "identified by the analysis to the project brief. "
                "These are clarification points, not confirmed requirements."
            )
        }

        return {
            "reply": (
                "I reviewed the existing analysis. Some details still "
                "need client clarification. I've prepared a suggested "
                "addition to your brief. Review it before applying."
            ),
            "suggestion": suggestion
        }

    # 5. Default response
    return {
        "reply": (
            "I can help you understand your analysis, prepare questions "
            "for your client, or review your brief for missing details. "
            "Ask me about any of these."
        ),
        "suggestion": None
    }

@app.post("/api/assistant/chat")
def assistant_chat(payload: AssistantChatRequest):
    return mock_assistant_response(payload)
