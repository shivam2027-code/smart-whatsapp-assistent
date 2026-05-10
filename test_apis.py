import os
from dotenv import load_dotenv
from twilio.rest import Client as TwilioClient
from groq import Groq

load_dotenv()

# Test Twilio
try:
    twilio = TwilioClient(os.getenv("TWILIO_ACCOUNT_SID"), os.getenv("TWILIO_AUTH_TOKEN"))
    msg = twilio.messages.create(
        body="Test message from bot",
        from_=os.getenv("TWILIO_WHATSAPP_NUMBER"),
        to="whatsapp:+919876543210" # just a dummy test to see if credentials are valid
    )
    print("Twilio OK, SID:", msg.sid)
except Exception as e:
    print("Twilio Error:", e)

# Test Groq
try:
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": "hello"}],
        max_tokens=10
    )
    print("Groq OK:", completion.choices[0].message.content.strip())
except Exception as e:
    print("Groq Error:", e)

