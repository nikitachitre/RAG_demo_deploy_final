import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from langchain.tools import tool
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain.agents import create_agent
from langchain_google_genai import (
    GoogleGenerativeAIEmbeddings,
    ChatGoogleGenerativeAI
)

from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from langchain_core.runnables import (
    RunnablePassthrough,
    RunnableLambda
)
from routers.agent_router import create_agent_router


# ==========================================
# STEP 1: Load Environment Variables
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
print("BASE_DIR:", BASE_DIR)
print(".env exists:", (BASE_DIR / ".env").is_file())

load_dotenv()
# print("Key loaded:", bool(os.getenv("GOOGLE_API_KEY")))
# if not os.getenv("GOOGLE_API_KEY"):
#     raise ValueError("GOOGLE_API_KEY is missing")


# ==========================================
# STEP 2: Load Documents
# ==========================================

directory_path = BASE_DIR / "news_articles"

if not directory_path.is_dir():
    raise FileNotFoundError(
        f"Document directory not found: {directory_path}"
    )

documents = []

for file_path in sorted(directory_path.glob("*.txt")):

    loader = TextLoader(
        str(file_path),
        encoding="utf-8"
    )

    documents.extend(loader.load())

if not documents:
    raise ValueError("No .txt documents found")

print(f"Loaded {len(documents)} documents")


# ==========================================
# STEP 3: Chunk Documents
# ==========================================

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=100
)

chunks = text_splitter.split_documents(documents)

print(f"Created {len(chunks)} chunks")


# ==========================================
# STEP 4: Gemini Embeddings
# ==========================================

embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001"
)


# ==========================================
# STEP 5: ChromaDB Vector Store
# ==========================================

vectorstore = Chroma(
    collection_name="document_qa_langchain",
    embedding_function=embeddings,
    persist_directory=str(
        BASE_DIR / "chroma_persistent_storage"
    )
)

# Deterministic IDs allow updated chunks to replace
# previous chunks with the same source and position.
import hashlib

chunk_ids = []

for index, chunk in enumerate(chunks):
    source = chunk.metadata.get("source", "unknown")
    raw_id = f"{source}:{index}"

    chunk_ids.append(
        hashlib.sha256(raw_id.encode()).hexdigest()
    )

# Add or update documents.
vectorstore.add_documents(
    documents=chunks,
    ids=chunk_ids
)

print("Documents stored in ChromaDB")


# ==========================================
# STEP 6: Retriever
# ==========================================

retriever = vectorstore.as_retriever(
    search_kwargs={"k": 2}
)


# ==========================================
# STEP 7: Prompt Template
# ==========================================

prompt = ChatPromptTemplate.from_template("""
You are a helpful assistant.

Use only the supplied context to answer.

If the answer is not found in the context,
say you don't know.

Keep the answer concise.

Context:
{context}

Question:
{question}
""")


# ==========================================
# STEP 8: Gemini LLM
# ==========================================

llm = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite",
    temperature=0,
    max_retries=2
)


# ==========================================
# STEP 9: Format Retrieved Documents
# ==========================================

from langchain.tools import tool

@tool
def search_documents(query: str) -> str:
    """
    Search the local knowledge base for information
    about Spring Boot, Spring AI, and related topics.
    """

    docs = retriever.invoke(query)

    if not docs:
        return "No relevant documents found."

    return "\n\n".join(
        f"Source: {doc.metadata.get('source', 'unknown')}\n"
        f"Content: {doc.page_content}"
        for doc in docs
    )


 

@tool
def calculator(a: float, b: float, operation: str) -> str:
    """
    Perform arithmetic calculations on two numbers.

    Supported operations:
    add, subtract, multiply, divide.
    """

    if operation == "add":
        result = a + b

    elif operation == "subtract":
        result = a - b

    elif operation == "multiply":
        result = a * b

    elif operation == "divide":
        if b == 0:
            return "Error: Cannot divide by zero."
        result = a / b

    else:
        return "Error: Unsupported operation."

    return str(result)
# ==========================================
# STEP 10: Create RAG Chain
# ==========================================


 

tools = [
    search_documents,
    calculator
]

agent = create_agent(
    model=llm,
    tools=tools,
    system_prompt="""
    You are a helpful AI assistant.

    You have access to two tools:

    1. search_documents:
       Search the knowledge base for information
       about Spring Boot, Spring AI, and related topics.

    2. calculator:
       Perform arithmetic calculations.

    Instructions:

    - Use search_documents for knowledge-base questions.
    - Use calculator for arithmetic calculations.
    - For document questions, answer only using retrieved context.
    - If the documents do not contain the answer, say you don't know.
    - Keep answers concise.
    """
)
# ==========================================
# STEP 11: Ask Question
# ==========================================

# questions = [
#     "What is Spring AI?",
#     "What is 25 multiplied by 4?",
#     "What is 100 divided by 5?"
# ]

def answer_question(question: str) -> str:
    """Ask the agent a question and return its answer."""
    print("\nQuestion:", question)

    response = agent.invoke({
        "messages": [
            {"role": "user", "content": question}
        ]
    })

    answer = response["messages"][-1].text()
    print("Answer:", answer)

    # Show which tools were called
    for message in response["messages"]:
        if getattr(message, "tool_calls", None):
            for call in message.tool_calls:
                print("Tool Used:", call["name"])
                print("Arguments:", call["args"])

    return answer


app = FastAPI(title="RAG Question Answering API")
app.include_router(create_agent_router(answer_question))


# for question in questions:
#     answer_question(question)
# python -m uvicorn main:app --reload