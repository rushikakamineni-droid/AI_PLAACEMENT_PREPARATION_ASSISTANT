
from pathlib import Path
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter

DOCUMENTS_FOLDER = Path("documents")

def load_pdfs():
    documents = []

    pdf_files = list(DOCUMENTS_FOLDER.glob("*.pdf"))

    if not pdf_files:
        raise FileNotFoundError(
            "No PDF files found inside documents folder."
        )

    for pdf_file in pdf_files:
        reader = PdfReader(str(pdf_file))

        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""

            if text.strip():
                documents.append({
                    "text": text,
                    "source": pdf_file.name,
                    "page": page_number
                })

    return documents


def split_documents(documents):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    chunks = []

    for document in documents:
        splits = splitter.split_text(document["text"])

        for chunk in splits:
            chunks.append({
                "text": chunk,
                "source": document["source"],
                "page": document["page"]
            })

    return chunks


if __name__ == "__main__":
    documents = load_pdfs()
    chunks = split_documents(documents)

    print("PDF processing successful!")
    print("Total pages extracted:", len(documents))
    print("Total chunks generated:", len(chunks))

    print("\nFirst chunk:")
    print(chunks[0]["text"][:500])
