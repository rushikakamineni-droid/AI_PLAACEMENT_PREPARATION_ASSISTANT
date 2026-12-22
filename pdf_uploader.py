
from pathlib import Path
from pypdf import PdfReader

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

from config import GOOGLE_API_KEY


DOCUMENTS_FOLDER = Path("documents")
DATABASE_FOLDER = "./chroma_db"


def upload_pdf(pdf_path):

    pdf_path = Path(pdf_path)

    # Check PDF file
    if pdf_path.suffix.lower() != ".pdf":
        return "Please upload a PDF file."

    # Extract PDF text
    reader = PdfReader(str(pdf_path))

    documents = []

    for page_number, page in enumerate(reader.pages, start=1):

        text = page.extract_text() or ""

        if text.strip():
            documents.append(
                Document(
                    page_content=text,
                    metadata={
                        "source": pdf_path.name,
                        "page": page_number
                    }
                )
            )

    if not documents:
        return "No readable text found in this PDF."

    # Split documents
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    chunks = splitter.split_documents(documents)

    # Initialize embeddings
    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        google_api_key=GOOGLE_API_KEY
    )

    # Connect to existing database
    vector_store = Chroma(
        collection_name="placement_documents",
        persist_directory=DATABASE_FOLDER,
        embedding_function=embeddings
    )

    # Add new PDF chunks
    vector_store.add_documents(chunks)

    return (
        f"PDF uploaded successfully!\n"
        f"Pages processed: {len(documents)}\n"
        f"Chunks stored: {len(chunks)}"
    )
