import os
from dotenv import load_dotenv

load_dotenv()

# Twilio — the bridge between WhatsApp and your server
TWILIO_ACCOUNT_SID     = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN      = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER")

# # Claude AI — generates the replies
# ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
# CLAUDE_MODEL      = "claude-sonnet-4-20250514"
# CLAUDE_MAX_TOKENS = 350

GROQ_API_KEY  = os.getenv("GROQ_API_KEY")
GROQ_MODEL    = "llama-3.3-70b-versatile"
GROQ_MAX_TOKENS = 350


# ChromaDB — local vector database that stores your documents
CHROMA_PATH     = "./chroma_db"
COLLECTION_NAME = "knowledge_base"

# Embedding model — converts text to vectors (free, runs locally)
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# Chunking settings — how documents are split
CHUNK_SIZE    = 400
CHUNK_OVERLAP = 40
TOP_K_RESULTS = 3

# Institute info — change this per client
INSTITUTE_NAME  = os.getenv("INSTITUTE_NAME",  "Delhi Study Hub")
INSTITUTE_PHONE = os.getenv("INSTITUTE_PHONE", "+91-9876543210")
INSTITUTE_EMAIL = os.getenv("INSTITUTE_EMAIL", "info@delhistudyhub.com")

# Leads file
LEADS_FILE = "leads.json"

def validate():
    required = {
        "TWILIO_ACCOUNT_SID":     TWILIO_ACCOUNT_SID,
        "TWILIO_AUTH_TOKEN":      TWILIO_AUTH_TOKEN,
        "TWILIO_WHATSAPP_NUMBER": TWILIO_WHATSAPP_NUMBER,
        "GROQ_API_KEY":GROQ_API_KEY,
    }
    missing = [k for k, v in required.items() if not v]
    if missing:
        raise EnvironmentError(f"Missing env variables: {missing}")
    print("✅ Config OK")