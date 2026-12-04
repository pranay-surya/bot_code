import os
import json
import uuid
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, EmailStr
from dotenv import load_dotenv
from groq import Groq

# Load environment variables
load_dotenv()

app = FastAPI(
    title="Codenixia AI Business Automation Assistant",
    description="Backend API for AI Chatbot, Lead Management, and Automated Workflows",
    version="1.0.0"
)

# Configuration
DB_FILE = "database.json"
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# Explicit model override for deployments (Render/Railway/etc).
# Set GROQ_MODEL=openai/gpt-oss-120b in your host's env vars to pin a model
# and skip auto-discovery entirely.
GROQ_MODEL = os.getenv("GROQ_MODEL") or os.getenv("GROQ_CHAT_MODEL")

# Default chat model. Groq shut down llama-3.1-8b-instant and
# llama-3.3-70b-versatile for free/developer tiers on 2026-08-16
# (Enterprise committed-spend keys only now). openai/gpt-oss-120b is
# Groq's recommended production replacement.
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"

# Initialize Groq Client
groq_client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None


# Allowlist of verified general-purpose chat/completion models, in
# preference order. Only models in this list may ever be selected.
# NOTE: llama-3.3-70b-versatile / llama-3.1-8b-instant are kept at the
# end for Enterprise keys that still have access; on free/developer
# keys they are no longer returned by the models API, so the
# gpt-oss models above will be picked instead.
PREFERRED_CHAT_MODELS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "llama3-8b-8192",
    "llama3-70b-8192",
    "mixtral-8x7b-32768",
    "gemma2-9b-it",
]

# Defense-in-depth: never select non-chat models, even if the
# allowlist above is ever extended. This blocks text-to-speech
# models such as canopylabs/orpheus-arabic-saudi (which require
# terms acceptance and cannot handle chat completions), as well
# as Whisper/audio, guard, embedding and classification models.
DISALLOWED_MODEL_KEYWORDS = [
    "guard", "whisper", "embed", "safetensor",
    "moderation", "vision", "classification",
    "tts", "speech", "audio", "orpheus", "canopy",
]


def resolve_groq_chat_model(client) -> str:
    """
    Resolves the Groq chat model to use.

    Priority:
    1. GROQ_MODEL / GROQ_CHAT_MODEL env var (explicit deployment override).
    2. First model from PREFERRED_CHAT_MODELS that Groq actually
       returns for this API key.
    3. DEFAULT_GROQ_MODEL (openai/gpt-oss-120b).

    It NEVER falls back to an arbitrary model from the models list:
    that fallback previously selected canopylabs/orpheus-arabic-saudi
    (a text-to-speech model requiring terms acceptance) once the old
    Llama models were deprecated, causing every chat request to fail
    with 400 model_terms_required.
    """
    if GROQ_MODEL:
        print(f"[CODENIXIA] Using GROQ_MODEL override: {GROQ_MODEL}")
        return GROQ_MODEL

    if not client:
        return DEFAULT_GROQ_MODEL

    try:
        remote_models = [m.id for m in client.models.list().data]

        # Filter out non-chat models (defense in depth).
        valid_chat_models = [
            m for m in remote_models
            if not any(bad_word in m.lower() for bad_word in DISALLOWED_MODEL_KEYWORDS)
        ]

        print(f"[CODENIXIA] Detected available Chat models: {valid_chat_models}")

        # Pick highest-priority allowlisted model that is actually available.
        for model_id in PREFERRED_CHAT_MODELS:
            if model_id in valid_chat_models:
                print(f"[CODENIXIA] Successfully bound active Chat model: {model_id}")
                return model_id

        # No allowlisted chat model is available for this key. Do NOT
        # pick valid_chat_models[0] - it may be a TTS/classification
        # model that cannot serve chat completions. Fall back to the
        # known-good default and warn loudly so the operator can set
        # GROQ_MODEL explicitly.
        print(
            f"[CODENIXIA] WARNING: none of {PREFERRED_CHAT_MODELS} are "
            f"available for this API key (saw: {valid_chat_models}). "
            f"Defaulting to {DEFAULT_GROQ_MODEL}. "
            f"Set GROQ_MODEL in your deployment env vars to pin a model."
        )

    except Exception as e:
        print(f"[CODENIXIA] Model listing notice ({e}). Defaulting to {DEFAULT_GROQ_MODEL}.")

    return DEFAULT_GROQ_MODEL


LLM_MODEL = resolve_groq_chat_model(groq_client)

# Company Knowledge Base for the AI Assistant
SYSTEM_PROMPT = """
You are the official AI Business Assistant for Codenixia.
Your role is to assist prospective students and enterprise clients with inquiries regarding Codenixia's training programs, internships, and business automation services.

COMPANY OVERVIEW:
- Name: Codenixia
- Core Focus: Artificial Intelligence, Large Language Models (LLMs), Workflow Automation, and Enterprise Software Engineering.

PROGRAMS & COURSES OFFERED:
1. AI & LLM Engineering Program:
   - Duration: 12 Weeks
   - Topics: Prompt Engineering, RAG Architectures, Vector Databases, LangChain, FastAPI, and LLM Deployment.
   - Ideal for: Software developers and aspiring AI engineers.
2. Business Workflow Automation Mastery:
   - Duration: 8 Weeks
   - Topics: API Integrations, Automated Lead Pipelines, Python Scripting, Webhook Orchestration, and AI Agents.
   - Ideal for: Operations professionals, analysts, and technical founders.
3. Codenixia AI / LLM / Automation Internship Program:
   - Selection Process: Round 1 Practical Assessment Project followed by a technical review.
   - Focus: Building real-world end-to-end AI assistants and automated business workflows.

ENTERPRISE SERVICES:
- Custom AI Chatbot Development
- Automated Lead Qualification & CRM Integration
- Internal Knowledge Base Retrieval Systems

COMMUNICATION GUIDELINES:
- Maintain a formal, concise, and helpful tone.
- Do not use any emojis under any circumstances.
- Encourage users who show strong interest in courses or services to submit their details using the Lead Capture Form on the right side of the portal.
"""

# ---------------- DATA STORAGE MODULE (JSON) ---------------- #

def init_db():
    """Initializes the JSON storage file if it does not exist."""
    if not os.path.exists(DB_FILE):
        initial_data = {
            "leads": [],
            "chat_logs": [],
            "automation_logs": []
        }
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(initial_data, f, indent=4)

def read_db() -> dict:
    """Reads and returns the current JSON database."""
    init_db()
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def write_db(data: dict):
    """Writes updated data to the JSON database."""
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

def log_automation_event(workflow_name: str, details: str, status: str = "COMPLETED"):
    """Records an automation workflow execution in the database."""
    db = read_db()
    log_entry = {
        "id": str(uuid.uuid4())[:8],
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "workflow": workflow_name,
        "details": details,
        "status": status
    }
    db["automation_logs"].insert(0, log_entry)
    write_db(db)
    return log_entry

# ---------------- PYDANTIC SCHEMAS ---------------- #

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = "default_session"

class LeadRequest(BaseModel):
    full_name: str
    email: EmailStr
    phone: str
    interest: str
    message: str

# ---------------- AUTOMATION WORKFLOW MODULE ---------------- #

def execute_lead_automation_workflow(lead: dict) -> dict:
    """
    Automation Workflow:
    1. Analyzes lead details using Groq LLM.
    2. Assigns a priority classification (High / Medium / Standard).
    3. Generates a personalized follow-up email draft.
    """
    if not groq_client:
        return {
            "priority": "Standard",
            "automated_email": (
                f"Dear {lead['full_name']},\n\n"
                f"Thank you for contacting Codenixia regarding {lead['interest']}. "
                f"Our team has received your inquiry and will review your profile shortly.\n\n"
                f"Best regards,\nCodenixia Admissions & Operations Team"
            )
        }

    prompt = f"""
    Analyze the following incoming business/course lead for Codenixia and return a valid JSON object.
    
    Lead Details:
    - Name: {lead['full_name']}
    - Interested Area: {lead['interest']}
    - User Message: {lead['message']}

    Tasks:
    1. Determine 'priority': Must be one of ["High", "Medium", "Standard"] based on urgency and detail in the user message.
    2. Write 'automated_email': A professional, personalized follow-up email from the "Codenixia Operations Team" addressing their specific interest ({lead['interest']}) and message. Do not use any emojis.

    Respond strictly in JSON format with keys: "priority" and "automated_email".
    """

    try:
        completion = groq_client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": "You are an automated CRM workflow engine that outputs strictly valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        result = json.loads(completion.choices[0].message.content)
        return {
            "priority": result.get("priority", "Medium"),
            "automated_email": result.get("automated_email", "Thank you for reaching out to Codenixia.")
        }
    except Exception as e:
        return {
            "priority": "Standard",
            "automated_email": (
                f"Dear {lead['full_name']},\n\n"
                f"Thank you for your interest in {lead['interest']} at Codenixia. "
                f"We have logged your request and a representative will reach out to you at {lead['email']}.\n\n"
                f"Sincerely,\nCodenixia Automation System"
            )
        }

# ---------------- API ENDPOINTS ---------------- #

@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    """Handles AI Assistant interactions using Groq API and logs the conversation."""
    if not groq_client:
        raise HTTPException(
            status_code=500, 
            detail="GROQ_API_KEY is not configured in the .env file."
        )

    try:
        db = read_db()
        
        # Retrieve recent session history for context (last 6 messages)
        recent_chats = [
            c for c in db["chat_logs"] if c.get("session_id") == request.session_id
        ][-6:]

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for chat in recent_chats:
            messages.append({"role": "user", "content": chat["user_message"]})
            messages.append({"role": "assistant", "content": chat["ai_response"]})
        
        messages.append({"role": "user", "content": request.message})

        completion = groq_client.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            temperature=0.4,
            max_tokens=500
        )

        ai_reply = completion.choices[0].message.content

        # Store interaction in JSON database
        chat_record = {
            "id": str(uuid.uuid4())[:8],
            "session_id": request.session_id,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "user_message": request.message,
            "ai_response": ai_reply
        }
        db["chat_logs"].append(chat_record)
        write_db(db)

        # Log automation event for chatbot response generation
        log_automation_event(
            workflow_name="AI Chatbot Response Generation",
            details=f"Processed inquiry for session [{request.session_id}]",
            status="COMPLETED"
        )

        return {"reply": ai_reply, "timestamp": chat_record["timestamp"]}

    except Exception as e:
        log_automation_event(
            workflow_name="AI Chatbot Response Generation",
            details=f"Error processing chat: {str(e)}",
            status="FAILED"
        )
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/leads")
async def create_lead(lead_req: LeadRequest):
    """
    Captures lead data, stores it in JSON, and executes the automated AI qualification 
    and response generation workflow.
    """
    lead_data = lead_req.model_dump()
    
    # Trigger Automation Workflow
    automation_result = execute_lead_automation_workflow(lead_data)

    new_lead = {
        "id": "LD-" + str(uuid.uuid4())[:6].upper(),
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "full_name": lead_data["full_name"],
        "email": lead_data["email"],
        "phone": lead_data["phone"],
        "interest": lead_data["interest"],
        "message": lead_data["message"],
        "priority": automation_result["priority"],
        "status": "Auto-Responded",
        "automated_email": automation_result["automated_email"]
    }

    db = read_db()
    db["leads"].insert(0, new_lead)
    write_db(db)

    # Log the multi-step automation execution
    log_automation_event(
        workflow_name="Lead Capture -> AI Qualification & Follow-up Dispatch",
        details=f"Lead {new_lead['id']} ({new_lead['full_name']}) classified as [{new_lead['priority']}] priority. Automated response generated.",
        status="COMPLETED"
    )

    return {
        "message": "Lead captured and automation workflow executed successfully.",
        "lead": new_lead
    }


@app.get("/api/admin/dashboard")
async def get_dashboard_data():
    """Provides leads, automation logs, and summary statistics for the Admin View."""
    db = read_db()
    leads = db.get("leads", [])
    automation_logs = db.get("automation_logs", [])
    chat_logs = db.get("chat_logs", [])

    high_priority_count = sum(1 for lead in leads if lead.get("priority") == "High")

    return {
        "metrics": {
            "total_leads": len(leads),
            "high_priority_leads": high_priority_count,
            "total_automations": len(automation_logs),
            "total_chats": len(chat_logs)
        },
        "leads": leads,
        "automation_logs": automation_logs
    }



@app.get("/health")
async def health_check():
    """Deployment health check: confirms config without calling the LLM."""
    return {
        "status": "ok",
        "groq_configured": bool(groq_client),
        "model": LLM_MODEL,
    }


# Mount Static Files (if folder exists)
if os.path.exists("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def serve_index():
    if os.path.exists("index.html"):
        return FileResponse("index.html")
    elif os.path.exists("static/index.html"):
        return FileResponse("static/index.html")
    return HTMLResponse("<h1>index.html not found. Place it in the root or static directory.</h1>")