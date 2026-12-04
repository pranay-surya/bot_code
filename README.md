# AI-Powered Business Automation Assistant

### Codenixia Practical Assessment Project \| Round 1 Selection

An end-to-end, full-stack business automation and client onboarding
platform developed for Codenixia. The system combines an LLM-powered
business assistant, automated lead qualification, an intelligent
response generation pipeline, zero-setup JSON data persistence, and an
administrative operations dashboard.

------------------------------------------------------------------------

## 1. Project Overview & Assessment Mapping

This project fulfills all mandatory modules specified in the **Codenixia
Round 1 Selection Assessment**:

  -----------------------------------------------------------------------
  Mandatory Module                    Implementation Details
  ----------------------------------- -----------------------------------
  **1. AI Assistant / Chatbot**       Powered by Groq API with automatic
                                      model discovery. Grounded with
                                      Codenixia company knowledge,
                                      training courses, internship
                                      details, and enterprise automation
                                      services.

  **2. Lead Capture System**          Front-facing inquiry and enrollment
                                      portal capturing Full Name, Email
                                      Address, Phone Number, Program
                                      Interest, and Technical Background.

  **3. Data Storage**                 Zero-configuration, file-based JSON
                                      persistence (`database.json`)
                                      storing leads, conversation
                                      sessions, and automation audit logs
                                      with full ACID-like file writes.

  **4. Automation Workflow**          **Multi-Step AI Pipeline:** Form
                                      submission automatically triggers
                                      the LLM to analyze the prospect's
                                      background, assign an urgency-based
                                      Priority Tier (`High`, `Medium`,
                                      `Standard`), generate a
                                      personalized follow-up dispatch,
                                      attach it to the lead record, and
                                      log execution timestamps.

  **5. Dashboard / Admin View**       Built-in operations dashboard
                                      displaying real-time KPI metrics, a
                                      structured lead management database
                                      with response inspection, and an
                                      automation audit ledger.
 
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 2. Architecture & Technology Stack

-   **Backend Framework:** FastAPI (Python 3.10+)
-   **AI / LLM Engine:** Groq API (`openai/gpt-oss-120b` /
    `openai/gpt-oss-20b` with automated runtime model resolution;
    pin via `GROQ_MODEL` env var — see Deployment note)
-   **Data Storage:** Local JSON Format (`database.json`)
-   **Data Validation & Typing:** Pydantic v2 with Email Validation
-   **Frontend Interface:** Semantic HTML5, Vanilla JavaScript (ES6+),
    Corporate Blue Design System, Google Fonts (`Inter`), Zero Emojis

### Project Structure

``` text
codenixia-assistant/
├── main.py             # FastAPI server, Groq LLM integration, automation pipeline, and JSON storage
├── index.html          # Unified Client Portal & Admin Dashboard UI
├── requirements.txt    # Locked production dependencies
├── .env                # Environment credentials (GROQ_API_KEY)
└── database.json       # Auto-initialized JSON data store
```

------------------------------------------------------------------------

## 3. End-to-End System Workflow

### Workflow A: Intelligent Business Consultation (Chatbot Pipeline)

1.  **User Inquiry:** A prospect asks a question regarding courses,
    eligibility, or services via the Client Portal.
2.  **Context Assembly:** FastAPI retrieves the past conversation
    context (last 6 turns) and prepends the official Codenixia Knowledge
    Base system prompt.
3.  **Inference:** The request is processed through the Groq high-speed
    inference engine.
4.  **Data Logging:** Both user message and AI response are written to
    `database.json` under `chat_logs`.
5.  **Audit Event:** An execution event
    (`AI Chatbot Response Generation`) is added to the system audit
    ledger.

### Workflow B: Automated Lead Qualification & Dispatch Pipeline (Lead Workflow)

``` text
[User Form Submission]
          |
          v
[Pydantic Validation (Email, Phone, Interest)]
          |
          v
[Groq LLM Automation Pipeline]
          |
          +-- Contextual Analysis of Background & Requirements
          |
          +-- Priority Classification: High | Medium | Standard
          |
          +-- Tailored Onboarding Follow-Up Email Generation
          |
          v
[Atomic Write to database.json (leads array)]
          |
          v
[System Audit Log Generation (automation_logs array)]
          |
          v
[Real-Time Feedback to Client & Synchronized Admin Dashboard Display]
```

------------------------------------------------------------------------

## 4. Local Installation & Execution Guide

### Prerequisites

-   Python 3.10, 3.11, 3.12, or 3.13 installed.
-   A valid Groq API Key (obtainable at
    [console.groq.com](https://console.groq.com)).

### Step 1: Clone or Navigate to Project Directory

``` bash
cd codenixia-assistant
```

### Step 2: Create and Activate Virtual Environment

**On Windows (PowerShell):**

``` powershell
python -m venv venv
venv\Scripts\activate
```

**On macOS / Linux:**

``` bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Required Dependencies

``` bash
pip install -r requirements.txt
```

Ensure your `requirements.txt` contains:

``` text
fastapi==0.115.0
uvicorn==0.30.6
groq>=0.18.0
httpx<0.28.0
python-dotenv==1.0.1
pydantic==2.9.2
email-validator>=2.2.0
```

### Step 4: Configure Environment Variables

Create a file named `.env` in the root directory:

``` ini
GROQ_API_KEY=gsk_your_actual_groq_api_key_here
```

### Step 5: Start the Server

``` bash
uvicorn main:app --reload
```

The system will initialize, run model auto-detection, and host the
platform at:

``` text
http://127.0.0.1:8000
```

------------------------------------------------------------------------

## 5. API Endpoint Specifications

### Client & Automation Endpoints

#### `POST /api/chat`

Processes conversational queries with session-aware context.

**Payload:**

``` json
{
  "message": "Tell me about the 12-week AI Engineering course.",
  "session_id": "SES-A1B2C3"
}
```

**Response:**

``` json
{
  "reply": "The AI & LLM Engineering Program at Codenixia covers...",
  "timestamp": "2025-02-18 14:30:00"
}
```

#### `POST /api/leads`

Captures lead information, executes the AI qualification workflow, and
updates storage.

**Payload:**

``` json
{
  "full_name": "Aarav Sharma",
  "email": "aarav.sharma@example.com",
  "phone": "+91 98765 43210",
  "interest": "AI & LLM Engineering Program",
  "message": "Senior Python developer looking to build production RAG systems."
}
```

**Response:**

``` json
{
  "message": "Lead captured and automation workflow executed successfully.",
  "lead": {
    "id": "LD-A4E2B1",
    "timestamp": "2025-02-18 14:32:10",
    "full_name": "Aarav Sharma",
    "email": "aarav.sharma@example.com",
    "priority": "High",
    "status": "Auto-Responded",
    "automated_email": "Dear Aarav Sharma,\n\nThank you for contacting Codenixia..."
  }
}
```

### Administrative Endpoints

#### `GET /api/admin/dashboard`

Aggregates and delivers live telemetry, lead tables, and audit logs.

**Response keys:**

-   `metrics` --- Object containing dashboard metrics.
-   `leads` --- Array containing captured lead records.
-   `automation_logs` --- Array containing automation audit records.

#### `GET /health`

Health check + active model inspection (use after deploy to verify fix).

**Response:**

``` json
{
  "status": "ok",
  "groq_configured": true,
  "model": "openai/gpt-oss-120b"
}
```

> **Deployment note (fixes `model_terms_required`):** Groq retired
> `llama-3.1-8b-instant` / `llama-3.3-70b-versatile` for free/developer
> tiers on 2026-08-16. This repo now defaults to
> `openai/gpt-oss-120b`. If your host still reports
> `canopylabs/orpheus-arabic-saudi`, set `GROQ_MODEL=openai/gpt-oss-120b`
> in Render/Railway env vars, redeploy, then hit `/health` to confirm.

------------------------------------------------------------------------

## 6. Verification and Testing Checklist

Use the following checklist to verify all functional requirements during
evaluation.

### AI Chatbot Test

-   [ ] Open `http://127.0.0.1:8000`.
-   [ ] Click **Available Courses** or **Internship Details** in the
    chat window.
-   [ ] Verify that the response accurately describes Codenixia programs
    without using emojis.

### Lead Capture & Automated Workflow Test

-   [ ] Fill out the form on the right side with test data.
-   [ ] Click **Submit & Run Automation**.
-   [ ] Observe the **Automation Workflow Executed** preview container
    appear below the form.
-   [ ] Verify that it displays an assigned Priority badge (`High`,
    `Medium`, or `Standard`) and an LLM-drafted email.

### Data Storage & Persistence Test

-   [ ] Open `database.json` in your code editor to verify that the lead
    and interaction have been recorded.
-   [ ] Stop the Uvicorn server (`Ctrl + C`) and restart it.
-   [ ] Confirm that all data remains intact after reload.

### Admin Dashboard Test

-   [ ] In the top navbar, click **Admin Dashboard**.
-   [ ] Confirm that the **Total Captured Leads** counter has increased.
-   [ ] Click **Inspect Response** next to your submitted lead to open
    the inspection modal.
-   [ ] Inspect the **Automation Workflow Audit Logs** table to confirm
    the timestamped execution record.
