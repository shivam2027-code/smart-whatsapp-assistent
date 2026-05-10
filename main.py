"""
main.py
───────
PURPOSE: The MAIN SERVER. This is what runs 24/7 on the internet.

HOW IT WORKS:
  When a student sends a WhatsApp message:
  1. WhatsApp → Twilio (receives the message)
  2. Twilio → YOUR SERVER (sends a POST request to /webhook)
  3. Your server → leads.py (check if this is a lead conversation)
  4. Your server → ai_reply.py (if not a lead, generate AI reply)
  5. Your server → Twilio (send reply back)
  6. Twilio → Student (delivers on WhatsApp)

ENDPOINTS:
  POST /webhook    — Twilio calls this for every WhatsApp message
  GET  /           — health check (shows server is running)
  GET  /stats      — knowledge base stats
  GET  /leads      — list of all captured leads (for client to check)

HOW TO RUN:
  python main.py
  (or: uvicorn main:app --reload --port 8000)

HOW TO EXPOSE TO INTERNET FOR TWILIO:
  Using ngrok (testing): ngrok http 8000
  Using Railway (production): push to GitHub, Railway auto-deploys

TWILIO WEBHOOK SETUP:
  1. Go to twilio.com → Messaging → Sandbox for WhatsApp
  2. In "When a message comes in" field, paste:
     https://YOUR_URL/webhook
  3. Set method to HTTP POST
  4. Save
"""

import os
import json
from datetime import datetime
from fastapi import FastAPI, Form, Response, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from twilio.rest import Client as TwilioClient
from twilio.twiml.messaging_response import MessagingResponse
import uvicorn

import config
from ai_reply import generate_reply, generate_greeting
from leads import process_lead_message, get_leads_summary
from ingester import get_stats

# ─────────────────────────────────────────────────────────
# STARTUP
# ─────────────────────────────────────────────────────────

# Validate config before starting
config.validate()

# Create FastAPI app
app = FastAPI(
    title        = f"{config.INSTITUTE_NAME} WhatsApp Bot",
    description  = "AI-powered WhatsApp chatbot for student queries",
    version      = "1.0.0"
)

# Create Twilio client (for sending messages)
twilio = TwilioClient(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)

# Track first-time users to send greeting
# In production, use a proper database — this resets on server restart
first_time_users: set = set()


# ─────────────────────────────────────────────────────────
# HELPER: Send a WhatsApp message
# ─────────────────────────────────────────────────────────

def send_whatsapp(to: str, body: str):
    """
    Send a WhatsApp message via Twilio.

    Args:
        to   : student's number, e.g. "whatsapp:+919876543210"
        body : text message to send
    """
    # WhatsApp has a 1600 char limit — split if needed
    if len(body) > 1500:
        body = body[:1497] + "..."

    try:
        msg = twilio.messages.create(
            body  = body,
            from_ = config.TWILIO_WHATSAPP_NUMBER,
            to    = to
        )
        print(f"  ✅ Sent to {to} | SID: {msg.sid}")
    except Exception as e:
        print(f"  ❌ Failed to send to {to}: {e}")


# ─────────────────────────────────────────────────────────
# MAIN WEBHOOK — Twilio calls this for every message
# ─────────────────────────────────────────────────────────

@app.post("/webhook")
async def whatsapp_webhook(
    Body        : str = Form(...),   # message text from student
    From        : str = Form(...),   # student's number e.g. whatsapp:+919876543210
    To          : str = Form(...),   # your Twilio number
    ProfileName : str = Form(default="Unknown"),  # student's WhatsApp name
):
    """
    CALLED BY TWILIO for every incoming WhatsApp message.

    Form fields come from Twilio's POST request.
    Full list of Twilio params: https://www.twilio.com/docs/messaging/guides/webhook-request

    FLOW:
    1. Log the incoming message
    2. Send typing indicator (optional — shows "typing...")
    3. Check if this is a lead capture conversation
    4. If yes → handle lead flow
    5. If no  → generate AI reply using RAG + Claude
    6. Send reply back to student
    7. Return empty TwiML (required by Twilio)
    """
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"\n[{timestamp}] 📩 {ProfileName} ({From}): {Body[:100]}")

    # ── Step 1: First-time greeting ──────────────────────
    if From not in first_time_users:
        first_time_users.add(From)
        greeting = generate_greeting(From)
        send_whatsapp(From, greeting)
        # Still process their first message below

    # ── Step 2: Check lead capture flow ─────────────────
    # Returns a reply if this is part of lead conversation, else None
    lead_reply = process_lead_message(phone=From, message=Body)

    if lead_reply:
        # This message is part of lead capture
        print(f"  🎯 Lead flow active for {From}")
        send_whatsapp(From, lead_reply)
    else:
        # ── Step 3: Normal AI reply ──────────────────────
        print(f"  🤖 Generating AI reply...")
        reply = generate_reply(Body)
        print(f"  💬 Reply: {reply[:80]}...")
        send_whatsapp(From, reply)

    # ── Step 4: Return empty TwiML ───────────────────────
    # Twilio expects a valid TwiML response, even if empty
    # (We already sent the reply via the Twilio client above,
    #  so we return an empty response here)
    twiml = MessagingResponse()
    return Response(
        content      = str(twiml),
        media_type   = "application/xml"
    )


# ─────────────────────────────────────────────────────────
# OTHER ENDPOINTS
# ─────────────────────────────────────────────────────────

@app.get("/")
def health_check():
    """
    Health check endpoint.
    Visit this URL to confirm your server is running.
    Also shows basic stats.
    """
    stats = get_stats()
    return {
        "status"       : "✅ running",
        "institute"    : config.INSTITUTE_NAME,
        "knowledge_base": stats,
        "uptime"       : "server is live",
        "webhook_url"  : "Set POST /webhook as your Twilio webhook"
    }


@app.get("/stats")
def knowledge_stats():
    """Show knowledge base statistics"""
    stats = get_stats()
    return JSONResponse(stats)


@app.get("/leads")
def view_leads():
    """
    View all captured leads.
    Share this URL with the client so they can check leads anytime.
    In production, add password protection!
    """
    summary = get_leads_summary()
    return PlainTextResponse(summary)


@app.get("/leads/json")
def leads_json():
    """Return leads as JSON for integration with other tools"""
    from leads import load_all_leads
    return JSONResponse(load_all_leads())


@app.post("/test")
async def test_message(request: Request):
    """
    Test the bot without WhatsApp.
    Send POST with JSON: {"message": "your question here"}
    Useful for testing before connecting to Twilio.

    Example:
        curl -X POST http://localhost:8000/test \
             -H "Content-Type: application/json" \
             -d '{"message": "What is the fee for JEE?"}'
    """
    data    = await request.json()
    message = data.get("message", "Hello")
    reply   = generate_reply(message)
    return {"question": message, "reply": reply}


# ─────────────────────────────────────────────────────────
# START SERVER
# ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print(f"  🤖 {config.INSTITUTE_NAME} WhatsApp Bot")
    print("=" * 60)
    print(f"  📊 Knowledge base: {get_stats()['total_chunks']} chunks")
    print(f"  🌐 Server starting on http://localhost:8000")
    print(f"  📋 Health check: http://localhost:8000/")
    print(f"  🧪 Test endpoint: POST http://localhost:8000/test")
    print(f"  👥 View leads: http://localhost:8000/leads")
    print("=" * 60)
    print("\n  Next steps:")
    print("  1. Run: ngrok http 8000")
    print("  2. Copy the https://xxx.ngrok.io URL")
    print("  3. Paste https://xxx.ngrok.io/webhook in Twilio\n")

    uvicorn.run(
        "main:app",
        host     = "0.0.0.0",
        port     = 8000,
        reload   = True,      # auto-restart when you edit code
        log_level= "info"
    )
