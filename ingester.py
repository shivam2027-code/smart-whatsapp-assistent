import os
import re
import requests
import chromadb
from pathlib import Path
from sentence_transformers import SentenceTransformer
import config

# ── Load embedding model (runs locally, no API needed) ──
print("⏳ Loading embedding model...")
embedder   = SentenceTransformer(config.EMBEDDING_MODEL)
print("✅ Embedding model ready")

# ── Connect to ChromaDB ──────────────────────────────────
chroma     = chromadb.PersistentClient(path=config.CHROMA_PATH)
collection = chroma.get_or_create_collection(config.COLLECTION_NAME)


# ────────────────────────────────────────────────────────
# LOADERS — read different file types, return plain text
# ────────────────────────────────────────────────────────

def load_txt(path):
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    print(f"  📄 TXT loaded: {len(text):,} chars")
    return text

def load_pdf(path):
    from pypdf import PdfReader
    reader = PdfReader(path)
    pages  = []
    for i, page in enumerate(reader.pages):
        t = page.extract_text()
        if t and t.strip():
            pages.append(f"[Page {i+1}]\n{t}")
    text = "\n\n".join(pages)
    print(f"  📕 PDF loaded: {len(reader.pages)} pages")
    return text

def load_docx(path):
    from docx import Document
    doc  = Document(path)
    text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    print(f"  📝 DOCX loaded: {len(text):,} chars")
    return text

def load_website(url):
    from bs4 import BeautifulSoup
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
    except Exception as e:
        print(f"  ⚠️  Website failed: {e}")
        return ""
    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script","style","nav","footer","header","aside"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    text = re.sub(r'\n{3,}', '\n\n', text).strip()
    print(f"  🌐 Website loaded: {len(text):,} chars")
    return text

def load_csv(path, columns=None):
    import pandas as pd
    df = pd.read_excel(path) if path.endswith((".xlsx",".xls")) else pd.read_csv(path)
    if columns:
        df = df[[c for c in columns if c in df.columns]]
    rows = []
    for _, row in df.iterrows():
        line = " | ".join(
            f"{col}: {val}"
            for col, val in row.items()
            if str(val).strip() not in ("","nan","None")
        )
        if line:
            rows.append(line)
    print(f"  📊 CSV loaded: {len(rows)} rows")
    return "\n".join(rows)


# ────────────────────────────────────────────────────────
# CHUNKER — splits long text into overlapping pieces
# ────────────────────────────────────────────────────────

def chunk_text(text):
    """
    Splits text into chunks of 400 words with 40 word overlap.

    WHY OVERLAP?
    So answers that span two chunks don't get cut off.
    Like a sliding window — each chunk shares some words with the next.
    """
    words  = text.split()
    chunks = []
    step   = config.CHUNK_SIZE - config.CHUNK_OVERLAP
    i      = 0
    while i < len(words):
        chunk = " ".join(words[i : i + config.CHUNK_SIZE])
        if len(chunk.strip()) > 50:
            chunks.append(chunk.strip())
        i += step
    print(f"  ✂️  Split into {len(chunks)} chunks")
    return chunks


# ────────────────────────────────────────────────────────
# INDEXER — embeds chunks and saves to ChromaDB
# ────────────────────────────────────────────────────────

def index_chunks(chunks, source_name):
    """
    Converts each chunk to a vector and stores in ChromaDB.

    A vector is just a list of 384 numbers that represent
    the MEANING of the text — not the exact words.
    This is what allows semantic search to work.
    """
    if not chunks:
        print(f"  ⚠️  No chunks to index")
        return

    existing = collection.count()
    ids      = [f"{source_name}_{existing + i}" for i in range(len(chunks))]

    print(f"  🔢 Generating embeddings...")
    embeddings = embedder.encode(chunks, show_progress_bar=True, batch_size=32).tolist()

    collection.add(
        documents  = chunks,
        embeddings = embeddings,
        ids        = ids,
        metadatas  = [{"source": source_name} for _ in chunks]
    )
    print(f"  ✅ Indexed {len(chunks)} chunks from '{source_name}'")


# ────────────────────────────────────────────────────────
# MAIN INGEST — auto detects file type and indexes it
# ────────────────────────────────────────────────────────

def ingest(source, source_type="auto", **kwargs):
    print(f"\n📥 Ingesting: {source[:70]}...")

    if source_type == "auto":
        s = source.lower()
        if s.startswith("http") and ("youtube.com" in s or "youtu.be" in s):
            source_type = "youtube"
        elif s.startswith("http"):
            source_type = "website"
        elif s.endswith(".pdf"):
            source_type = "pdf"
        elif s.endswith(".docx"):
            source_type = "docx"
        elif s.endswith((".xlsx",".xls",".csv")):
            source_type = "csv"
        else:
            source_type = "txt"

    loaders = {
        "txt"     : lambda: load_txt(source),
        "pdf"     : lambda: load_pdf(source),
        "docx"    : lambda: load_docx(source),
        "website" : lambda: load_website(source),
        "csv"     : lambda: load_csv(source, kwargs.get("columns")),
        "text"    : lambda: source,
    }

    raw_text = loaders[source_type]()
    if not raw_text or not raw_text.strip():
        print(f"  ⚠️  No text extracted")
        return

    chunks      = chunk_text(raw_text)
    source_name = re.sub(r'[^\w]', '_', source[:40])
    index_chunks(chunks, source_name)


# ────────────────────────────────────────────────────────
# SEARCH — used by ai_reply.py to find relevant chunks
# ────────────────────────────────────────────────────────

def search(query):
    """
    Converts the question to a vector and finds the
    3 most similar chunks in ChromaDB.
    Returns the actual text of those chunks.
    """
    if collection.count() == 0:
        return ["No knowledge base found. Please run ingester first."]

    query_vec = embedder.encode([query]).tolist()
    results   = collection.query(
        query_embeddings = query_vec,
        n_results        = min(config.TOP_K_RESULTS, collection.count())
    )
    return results["documents"][0]


# ────────────────────────────────────────────────────────
# UTILITIES
# ────────────────────────────────────────────────────────

def get_stats():
    count = collection.count()
    return {
        "total_chunks" : count,
        "status"       : "ready" if count > 0 else "empty"
    }

def clear_knowledge_base():
    global collection
    chroma.delete_collection(config.COLLECTION_NAME)
    collection = chroma.get_or_create_collection(config.COLLECTION_NAME)
    print("🗑️  Knowledge base cleared")


# ────────────────────────────────────────────────────────
# RUN THIS FILE DIRECTLY to build knowledge base
# ────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  BUILDING KNOWLEDGE BASE")
    print("=" * 50)

    # Add your sources here — one line per source
    ingest("knowledge/coaching_faq.txt")

    # Uncomment to add more sources:
    # ingest("knowledge/brochure.pdf")
    # ingest("https://yourclientwebsite.com")

    print("\n" + "=" * 50)
    stats = get_stats()
    print(f"  ✅ Done! {stats['total_chunks']} chunks indexed")
    print(f"  Now run: python main.py")
    print("=" * 50)