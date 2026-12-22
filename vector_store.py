
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document

from config import GOOGLE_API_KEY
from document_processor import load_pdfs, split_documents

# Load and split PDF documents
pages = load_pdfs()
chunks = split_documents(pages)

# Convert chunks into LangChain documents
documents = [
    Document(
        page_content=chunk["text"],
        metadata={
            "source": chunk["source"],
            "page": chunk["page"]
        }
    )
    for chunk in chunks
]

# Initialize Google embeddings
embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001",
    google_api_key=GOOGLE_API_KEY
)

# Store vectors in ChromaDB
vector_store = Chroma.from_documents(
    documents=documents,
    embedding=embeddings,
    persist_directory="./chroma_db",
    collection_name="placement_documents"
)

print("ChromaDB storage successful!")
print("Total chunks stored:", len(documents))

# Test similarity search
results = vector_store.similarity_search(
    "Explain the important placement preparation topics",
    k=3
)

print("\nSearch test results:")
for result in results:
    print("\nSource:", result.metadata["source"])
    print("Page:", result.metadata["page"])
    print("Content:", result.page_content[:300])
