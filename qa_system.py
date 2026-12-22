
from langchain_google_genai import (
    ChatGoogleGenerativeAI,
    GoogleGenerativeAIEmbeddings
)
from langchain_chroma import Chroma

from config import GOOGLE_API_KEY

# Initialize embeddings
embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001",
    google_api_key=GOOGLE_API_KEY
)

# Connect to ChromaDB
vector_store = Chroma(
    collection_name="placement_documents",
    persist_directory="./chroma_db",
    embedding_function=embeddings
)

# Initialize Gemini
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    google_api_key=GOOGLE_API_KEY
)


def answer_question(question):

    # Retrieve top 3 relevant chunks
    retrieved_docs = vector_store.similarity_search(
        question,
        k=3
    )

    if not retrieved_docs:
        return (
            "The answer is not available in the uploaded materials.",
            []
        )

    # Prepare context
    context = "\n\n".join(
        f"Source: {doc.metadata['source']}\n"
        f"Page: {doc.metadata['page']}\n"
        f"Content: {doc.page_content}"
        for doc in retrieved_docs
    )

    # Create prompt
    prompt = f"""
You are an AI Placement Preparation Assistant.

Answer using ONLY the provided context.

Rules:
1. Do not use outside knowledge.
2. Do not invent information.
3. If the answer is unavailable, reply exactly:
   The answer is not available in the uploaded materials.
4. Give clear and simple answers.

Context:
{context}

Student Question:
{question}

Answer:
"""

    # Generate answer
    response = llm.invoke(prompt)

    answer_text = response.content

    # Convert response into clean text
    if isinstance(answer_text, list):
        answer_text = "\n".join(
            item["text"]
            for item in answer_text
            if isinstance(item, dict)
            and item.get("type") == "text"
        )

    # Collect source information
    sources = list(dict.fromkeys(
        f"{doc.metadata['source']} (Page {doc.metadata['page']})"
        for doc in retrieved_docs
    ))

    return answer_text, sources


# Test the assistant
if __name__ == "__main__":

    print("\n===== AI PLACEMENT PREPARATION ASSISTANT =====")
    print("Type 'exit' to stop.\n")

    while True:

        question = input("Ask your question: ")

        if question.lower().strip() == "exit":
            print("Thank you!")
            break

        answer, sources = answer_question(question)

        print("\nAI Answer:")
        print(answer)

        print("\nSources:")
        for source in sources:
            print("-", source)

        print("\n" + "=" * 50)
