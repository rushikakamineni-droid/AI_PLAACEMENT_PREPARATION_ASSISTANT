"""PDF upload/index/delete using the existing Chroma collection."""
import os, uuid, hashlib
from pathlib import Path
from datetime import datetime
from pypdf import PdfReader
from database import add_document, list_documents, delete_document

DOC_DIR = Path("documents")
DOC_DIR.mkdir(exist_ok=True)
COLLECTION = "placement_documents"
CHROMA_DIR = "./chroma_db"

def _vector_backend():
    from langchain_google_genai import GoogleGenerativeAIEmbeddings
    from chromadb import PersistentClient
    from dotenv import load_dotenv
    load_dotenv()
    key = os.getenv("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError("GOOGLE_API_KEY is missing from your .env file.")
    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001", google_api_key=key
    )
    client = PersistentClient(path=CHROMA_DIR)
    try:
        collection = client.get_collection(COLLECTION)
    except Exception:
        collection = client.create_collection(COLLECTION, metadata={"hnsw:space":"cosine"})
    return embeddings, collection

def upload_pdf(file_obj):
    src = getattr(file_obj, "name", None) or str(file_obj)
    src_path = Path(src)
    if src_path.suffix.lower() != ".pdf":
        raise ValueError(f"{src_path.name}: only PDF files are supported.")
    if not src_path.exists():
        raise ValueError(f"Cannot access uploaded file: {src_path}")
    raw = src_path.read_bytes()
    if not raw.startswith(b"%PDF"):
        raise ValueError(f"{src_path.name}: file is not a valid PDF.")
    digest = hashlib.sha256(raw).hexdigest()
    existing = [d for d in list_documents() if d.get("sha256") == digest]
    if existing:
        return f"Skipped duplicate: {src_path.name} is already indexed."
    reader = PdfReader(str(src_path))
    pages_text = []
    for n, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages_text.append((n,text))
    if not pages_text:
        raise ValueError(f"{src_path.name}: no extractable text was found.")
    chunks, metas, ids = [], [], []
    for page_no, text in pages_text:
        # Keep chunks page-local so citations remain precise.
        for start in range(0, len(text), 850):
            chunk = text[start:start+1000].strip()
            if chunk:
                chunks.append(chunk)
                metas.append({"source":src_path.name,"page":int(page_no),"document_id":digest})
                ids.append(f"{digest[:20]}_{len(ids)}")
    embeddings, collection = _vector_backend()
    vectors = embeddings.embed_documents(chunks)
    # Avoid duplicate ids if a prior partial upload occurred.
    collection.delete(where={"document_id":digest}) if collection.count() else None
    collection.add(ids=ids,documents=chunks,metadatas=metas,embeddings=vectors)
    doc_id = digest
    stored = DOC_DIR / f"{digest[:12]}_{src_path.name}"
    stored.write_bytes(raw)
    add_document({
        "id":doc_id,"filename":src_path.name,"filepath":str(stored),
        "size_bytes":len(raw),"uploaded_at":datetime.now().isoformat(timespec="seconds"),
        "pages":len(reader.pages),"chunks":len(chunks),"status":"Processed"
    })
    # sha256 is intentionally kept in id; duplicate detection is by id.
    return f"Successfully indexed {src_path.name}: {len(reader.pages)} pages, {len(chunks)} chunks."

def get_documents(search=""):
    return list_documents(search)

def remove_document(doc_id):
    rows = [d for d in list_documents() if d["id"] == doc_id]
    if not rows:
        return "Document was not found."
    try:
        _, collection = _vector_backend()
        if collection.count():
            collection.delete(where={"document_id":doc_id})
    except Exception as exc:
        raise RuntimeError(f"Could not remove vectors from ChromaDB: {exc}")
    path = Path(rows[0]["filepath"])
    if path.exists(): path.unlink()
    delete_document(doc_id)
    return f"Deleted {rows[0]['filename']} and its ChromaDB vectors."
