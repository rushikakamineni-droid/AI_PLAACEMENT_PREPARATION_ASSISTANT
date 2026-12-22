
from langchain_google_genai import ChatGoogleGenerativeAI
from config import GOOGLE_API_KEY

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    google_api_key=GOOGLE_API_KEY
)

response = llm.invoke(
    "Explain Python in two simple sentences."
)

print("\nGemini Response:")
print(response.content)
