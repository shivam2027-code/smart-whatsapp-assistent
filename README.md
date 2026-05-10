# WhatsApp AI Chatbot — Complete Guide

A fully working WhatsApp chatbot that answers student questions 24/7
using your institute's documents (PDF, website, FAQ files).
Built with Python, FastAPI, ChromaDB, and Claude AI.

---

## What This Does

- Student sends any question on WhatsApp
- Bot searches your knowledge base (PDFs, website, FAQs)
- Claude AI writes a natural, helpful reply
- Reply sent back in 2-3 seconds
- Captures leads (students interested in joining) automatically
- Business owner can view all leads at /leads

---

## Project Files Explained

```
whatsapp_chatbot/
│
├── config.py          ← All settings in one place (API keys, institute name)
│                         Every other file imports from here
│
├── ingester.py        ← Reads documents and stores them in ChromaDB
│                         Run ONCE per client to build knowledge base
│                         Supports: PDF, TXT, DOCX, website, YouTube, CSV
│
├── ai_reply.py        ← The brain — searches knowledge base + calls Claude
│                         Takes student question → returns helpful reply
│
├── leads.py           ← Detects interested students and captures their info
│                         Saves name, phone, course to leads.json
│
├── main.py            ← The main server (FastAPI)
│                         Receives WhatsApp messages from Twilio
│                         Calls ai_reply.py or leads.py
│                         Sends reply back via Twilio
│
├── knowledge/         ← Put client's documents here
│   └── coaching_faq.txt
│
├── chroma_db/         ← Auto-created by ingester.py (vector database)
│                         Do NOT edit manually
│
├── leads.json         ← Auto-created — all captured leads saved here
├── .env               ← Your API keys (NEVER push to GitHub)
├── .env.example       ← Template showing what keys you need
├── requirements.txt   ← All Python packages needed
└── Procfile           ← Tells Railway how to deploy
```

---

## Step 1 — Install Everything

```bash
# Make sure Python 3.10+ is installed
python --version

# Install all packages
pip install -r requirements.txt

# This downloads the embedding model too (200MB, one time only)
```

---

## Step 2 — Set Up API Keys

```bash
# Copy the example file
cp .env.example .env

# Edit .env with your real keys:
# 1. TWILIO keys: get from twilio.com → Console
# 2. ANTHROPIC key: get from console.anthropic.com → API Keys
# 3. Update INSTITUTE_NAME, INSTITUTE_PHONE, INSTITUTE_EMAIL
```

Your .env should look like:
```
TWILIO_ACCOUNT_SID=ACxxxxxx
TWILIO_AUTH_TOKEN=xxxxxx
TWILIO_WHATSAPP_NUMBER=whatsapp:+14155238886
ANTHROPIC_API_KEY=sk-ant-xxxxxx
INSTITUTE_NAME=Delhi Study Hub
INSTITUTE_PHONE=+91-9876543210
INSTITUTE_EMAIL=info@delhistudyhub.com
```

---

## Step 3 — Add Client's Knowledge

Edit `ingester.py` at the bottom — add all their sources:

```python
# For a coaching institute:
ingest("knowledge/coaching_faq.txt")
ingest("knowledge/brochure.pdf")
ingest("https://theirwebsite.com/courses")

# Then run it:
python ingester.py
```

This only needs to run ONCE (or when you add new documents).

---

## Step 4 — Set Up Twilio Sandbox (Free, For Testing)

1. Sign up at twilio.com (free)
2. Go to: Messaging → Try it out → Send a WhatsApp message
3. Follow instructions to join the sandbox:
   - You'll see: "Join [word]-[word]" — WhatsApp this to +1 (415) 523-8886
   - e.g., "join red-balloon"
4. Your number is now connected to the sandbox

---

## Step 5 — Run the Server

```bash
python main.py
```

You'll see:
```
✅ Config validated — all keys present
🤖 Delhi Study Hub WhatsApp Bot
📊 Knowledge base: 156 chunks
🌐 Server starting on http://localhost:8000
```

---

## Step 6 — Expose to Internet (ngrok for testing)

Twilio needs a public URL to send messages to your server.

```bash
# In a NEW terminal window:
ngrok http 8000

# You'll see something like:
# Forwarding  https://abc123.ngrok.io → http://localhost:8000
```

Copy that https URL (e.g., `https://abc123.ngrok.io`)

---

## Step 7 — Connect Twilio to Your Server

1. Go to twilio.com → Messaging → Settings → WhatsApp Sandbox Settings
2. In "When a message comes in" field, paste:
   `https://abc123.ngrok.io/webhook`
3. Set method to: HTTP POST
4. Click Save

---

## Step 8 — Test It!

Send any message to your Twilio sandbox number on WhatsApp:
- "What is the fee for JEE?"
- "What are the timings?"
- "How do I get admission?"

You should get a reply in 2-3 seconds!

---

## Step 9 — Test Without WhatsApp

```bash
curl -X POST http://localhost:8000/test \
     -H "Content-Type: application/json" \
     -d '{"message": "What is the fee for NEET?"}'
```

---

## Step 10 — Deploy to Railway (Production — Free)

Railway runs your bot 24/7 even when your laptop is off.

```bash
# 1. Install Railway CLI
npm install -g @railway/cli

# 2. Login
railway login

# 3. Create project
railway init

# 4. Add environment variables (same as your .env)
railway variables set TWILIO_ACCOUNT_SID=ACxxxxxx
railway variables set TWILIO_AUTH_TOKEN=xxxxxx
railway variables set TWILIO_WHATSAPP_NUMBER=whatsapp:+14155238886
railway variables set ANTHROPIC_API_KEY=sk-ant-xxxxxx
railway variables set INSTITUTE_NAME="Delhi Study Hub"
railway variables set INSTITUTE_PHONE=+91-9876543210
railway variables set INSTITUTE_EMAIL=info@delhistudyhub.com

# 5. Deploy
railway up

# 6. Get your URL
railway domain
# → yourapp.up.railway.app
```

Update Twilio webhook to: `https://yourapp.up.railway.app/webhook`

---

## Customizing for Each New Client

For each new client, you only need to change 3 things:

1. **Edit `.env`** — change INSTITUTE_NAME, INSTITUTE_PHONE, INSTITUTE_EMAIL
2. **Replace knowledge files** — put their PDFs/FAQ in `knowledge/` folder
3. **Edit bottom of `ingester.py`** — point to their files/website
4. **Run `python ingester.py`** — builds their knowledge base
5. **Deploy** — same code, new client done in 2 hours!

---

## Viewing Captured Leads

Visit: `http://localhost:8000/leads`

Or in production: `https://yourapp.up.railway.app/leads`

Share this URL with the client so they can check new leads daily.

---

## Costs

| Item | Cost |
|------|------|
| Railway hosting | Free ($5/month credit) |
| Twilio sandbox (testing) | Free |
| Twilio production | ~₹800/month (client pays) |
| Claude API (500 msgs/day) | ~₹200/month |
| ChromaDB | Free (runs locally) |
| **Your total cost** | **~₹200/month** |
| **Charge client** | **₹1,500-2,000/month** |
| **Your profit** | **₹1,300/month per client** |

---

## Troubleshooting

**"No knowledge base found" error:**
→ Run `python ingester.py` first

**Twilio webhook not receiving messages:**
→ Make sure ngrok is running and URL in Twilio is correct
→ Check ngrok dashboard at http://localhost:4040

**Claude API error:**
→ Check ANTHROPIC_API_KEY in .env

**Messages going to spam:**
→ For production, apply for official WhatsApp Business API through Twilio
→ Takes 2-3 days, Meta review required
