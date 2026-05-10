"""
ai_reply.py
───────────
PURPOSE:
Uses Groq instead of Claude for generating WhatsApp replies.

FLOW:
1. Search vector DB for relevant context
2. Build system prompt
3. Send context + student message to Groq
4. Return response
"""

from groq import Groq

import config
from ingester import search


# =========================================================
# CREATE GROQ CLIENT
# =========================================================

client = Groq(
    api_key=config.GROQ_API_KEY
)


# =========================================================
# GENERATE REPLY
# =========================================================

def generate_reply(student_message: str) -> str:

    # -----------------------------------------------------
    # STEP 1: SEARCH KNOWLEDGE BASE
    # -----------------------------------------------------

    relevant_chunks = search(student_message)

    context = "\n\n---\n\n".join(relevant_chunks)


    # -----------------------------------------------------
    # STEP 2: SYSTEM PROMPT
    # -----------------------------------------------------

    system_prompt = f"""
You are a helpful admission assistant for {config.INSTITUTE_NAME}.

You answer student questions via WhatsApp.

STRICT RULES:

1. ONLY use the information from the KNOWLEDGE BASE.
2. If answer is unavailable, say:
"I don't have that information right now. Please call us at {config.INSTITUTE_PHONE} or email {config.INSTITUTE_EMAIL}"

3. Keep replies SHORT (maximum 4-5 lines).
4. Be friendly and natural.
5. Never make up fees, dates, or timings.
6. Reply in the SAME LANGUAGE as the student.
7. Use simple WhatsApp-friendly formatting.
8. You may use 1-2 emojis.

KNOWLEDGE BASE:
{context}
"""


    # -----------------------------------------------------
    # STEP 3: CALL GROQ API
    # -----------------------------------------------------

    try:

        completion = client.chat.completions.create(

            model=config.GROQ_MODEL,

            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": student_message
                }
            ],

            temperature=0.3,

            max_tokens=config.GROQ_MAX_TOKENS
        )

        reply = completion.choices[0].message.content.strip()


    except Exception as e:

        print(f"❌ Groq API Error: {e}")

        reply = (
            f"Sorry, I'm having a technical issue right now.\n\n"
            f"Please call us at {config.INSTITUTE_PHONE} 🙏"
        )

    return reply


# =========================================================
# FIRST-TIME GREETING
# =========================================================

def generate_greeting(student_phone: str) -> str:

    return (
        f"👋 Hello! Welcome to {config.INSTITUTE_NAME}!\n\n"
        f"I'm your virtual assistant.\n\n"
        f"I can help you with:\n"
        f"📚 Courses\n"
        f"💰 Fees\n"
        f"⏰ Batch timings\n"
        f"📝 Admissions\n"
        f"📍 Location\n\n"
        f"What would you like to know?"
    )