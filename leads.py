"""
leads.py
────────
PURPOSE: Detect when a student is interested in admission and capture their details.

HOW LEAD CAPTURE WORKS:
  1. Student asks about "admission", "join", "fees", "enroll" etc.
  2. Bot detects this is a lead (potential paying student)
  3. Bot asks for their name and phone number
  4. Saves their info to leads.json
  5. Business owner gets notified

WHY THIS MATTERS FOR SELLING:
  This is the feature that makes the bot worth ₹10,000+.
  Without it: bot just answers questions.
  With it:    bot actively GENERATES REVENUE by capturing leads 24/7.

CONVERSATION FLOW:
  Student: "How do I get admission?"
  Bot:     "Great! I'd love to help. May I know your name?"
  Student: "Rahul"
  Bot:     "Thanks Rahul! What's your WhatsApp number so our counselor can call you?"
  Student: "9876543210"
  Bot:     "Perfect! Our team will call you within 2 hours. Meanwhile, which course are you interested in?"
"""

import json
import os
from datetime import datetime
import config


# ─────────────────────────────────────────────────────────
# INTENT DETECTION — is this student interested in joining?
# ─────────────────────────────────────────────────────────

# Keywords that suggest a student wants to join
ADMISSION_KEYWORDS = [
    "admission", "admit", "join", "enroll", "enrol", "register",
    "apply", "application", "how to join", "want to join",
    "i want", "interested", "kaise join", "admission kaise",
    "lena hai", "chahiye", "registration", "signup", "sign up"
]

def is_admission_query(message: str) -> bool:
    """
    Returns True if the message suggests the student wants to join.

    Examples that return True:
        "How do I get admission?" → True
        "I want to join JEE batch" → True
        "admission kaise lein?" → True
        "What are the fees?" → False (just info, not ready to join)
    """
    msg_lower = message.lower()
    return any(keyword in msg_lower for keyword in ADMISSION_KEYWORDS)


# ─────────────────────────────────────────────────────────
# CONVERSATION STATE — track multi-turn lead conversations
# ─────────────────────────────────────────────────────────

# In-memory store of ongoing lead conversations
# Key: student phone number
# Value: dict with state info
_lead_sessions: dict = {}


def get_lead_state(phone: str) -> dict | None:
    """Get the current lead capture state for a phone number."""
    return _lead_sessions.get(phone)


def start_lead_capture(phone: str):
    """Start lead capture flow for this student."""
    _lead_sessions[phone] = {
        "state":      "waiting_name",   # what we're waiting for
        "name":       None,
        "phone":      None,
        "course":     None,
        "started_at": datetime.now().isoformat()
    }


def clear_lead_session(phone: str):
    """Clear the lead session after capture is complete."""
    _lead_sessions.pop(phone, None)


# ─────────────────────────────────────────────────────────
# LEAD PROCESSING — handle each step of the conversation
# ─────────────────────────────────────────────────────────

def process_lead_message(phone: str, message: str) -> str | None:
    """
    Handle a message that's part of a lead capture conversation.

    Returns:
        str  — the bot's reply to send
        None — this message is NOT part of a lead conversation
                (let the normal RAG flow handle it)

    STATES:
        "waiting_name"   → student hasn't given name yet
        "waiting_phone"  → student gave name, waiting for their phone
        "waiting_course" → got name and phone, asking which course
        "complete"       → all info captured, session cleared
    """
    session = get_lead_state(phone)

    # Not in a lead conversation
    if not session:
        # Check if this message starts a lead conversation
        if is_admission_query(message):
            start_lead_capture(phone)
            return (
                f"That's wonderful! 🎉 We'd love to have you at "
                f"{config.INSTITUTE_NAME}.\n\n"
                f"To get started, may I know your name please?"
            )
        return None   # not a lead query — let RAG handle it

    # We're in a lead conversation — process based on current state
    state = session["state"]

    if state == "waiting_name":
        # Student just sent their name
        name = message.strip().title()
        session["name"]  = name
        session["state"] = "waiting_phone"
        return (
            f"Nice to meet you, {name}! 😊\n\n"
            f"What's your WhatsApp number so our counselor can "
            f"call you with all the details? (We'll call within 2 hours)"
        )

    elif state == "waiting_phone":
        # Student just sent their phone number
        # Extract digits only
        digits = re.sub(r'\D', '', message)
        if len(digits) < 10:
            return "Please share a valid 10-digit phone number so we can reach you."

        session["phone"] = digits[-10:]   # take last 10 digits
        session["state"] = "waiting_course"
        return (
            f"Perfect! Which course are you interested in?\n\n"
            f"1️⃣  JEE Main / Advanced\n"
            f"2️⃣  NEET\n"
            f"3️⃣  Class 11 / 12 Science\n"
            f"4️⃣  Foundation (Class 9-10)\n\n"
            f"Just reply with the number or course name."
        )

    elif state == "waiting_course":
        # Student told us the course
        session["course"] = message.strip()

        # Save the complete lead
        save_lead({
            "name":        session["name"],
            "phone":       session["phone"],
            "course":      session["course"],
            "source":      "WhatsApp Bot",
            "whatsapp_id": phone,
        })

        clear_lead_session(phone)

        return (
            f"✅ Thank you {session['name']}!\n\n"
            f"Your details have been saved. Our counselor will "
            f"call you on {session['phone']} within 2 hours.\n\n"
            f"Meanwhile, feel free to ask me anything about our courses, "
            f"fees, or timings! 😊"
        )

    return None   # fallback — shouldn't reach here


# ─────────────────────────────────────────────────────────
# LEAD STORAGE — save to JSON file
# ─────────────────────────────────────────────────────────

import re

def save_lead(lead_data: dict):
    """
    Save a captured lead to leads.json file.
    Creates the file if it doesn't exist.
    Appends to existing leads.
    """
    leads = load_all_leads()

    # Add timestamp
    lead_data["captured_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lead_data["id"]          = f"lead_{len(leads) + 1:04d}"
    lead_data["status"]      = "new"   # new / called / enrolled

    leads.append(lead_data)

    with open(config.LEADS_FILE, "w") as f:
        json.dump(leads, f, indent=2, ensure_ascii=False)

    print(f"  💾 Lead saved: {lead_data['name']} ({lead_data.get('phone', 'no phone')})")


def load_all_leads() -> list:
    """Load all saved leads from file."""
    if not os.path.exists(config.LEADS_FILE):
        return []
    with open(config.LEADS_FILE) as f:
        return json.load(f)


def get_leads_summary() -> str:
    """
    Return a summary of all leads.
    Shown on the /leads endpoint so the business owner can check.
    """
    leads = load_all_leads()
    if not leads:
        return "No leads captured yet."

    new_leads    = [l for l in leads if l.get("status") == "new"]
    total        = len(leads)
    total_new    = len(new_leads)

    lines = [
        f"📊 Total leads: {total} | New (uncalled): {total_new}",
        "─" * 40
    ]
    for lead in leads[-10:]:  # show last 10
        lines.append(
            f"• {lead.get('name','?')} | "
            f"{lead.get('phone','?')} | "
            f"{lead.get('course','?')} | "
            f"{lead.get('captured_at','?')} | "
            f"[{lead.get('status','new')}]"
        )
    return "\n".join(lines)
