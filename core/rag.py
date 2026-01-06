from langchain_huggingface import HuggingFaceEmbeddings, HuggingFaceEndpoint
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from langchain_community.document_loaders import CSVLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
import os

PERSIST_DIRECTORY = "db/chroma"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
LLM_REPO_ID = "mistralai/Mistral-7B-Instruct-v0.3"  # Change if needed

embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

def get_vectorstore():
    if os.path.exists(PERSIST_DIRECTORY):
        return Chroma(persist_directory=PERSIST_DIRECTORY, embedding_function=embeddings)
    return None

def format_docs(docs):
    return "\n\n".join(f"Source: {doc.metadata.get('source', 'MedEasy')}\n{doc.page_content}" for doc in docs)

def get_rag_chain():
    vectorstore = get_vectorstore()
    if not vectorstore:
        return None

    retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

    llm = HuggingFaceEndpoint(
    repo_id="mistralai/Mistral-7B-Instruct-v0.3",
    provider="novita",  # ← or "together", "fireworks", etc.
    huggingfacehub_api_token=os.getenv("HUGGINGFACEHUB_API_TOKEN"),
    temperature=0.3,
    max_new_tokens=512,
)

    prompt_template = """
You are a helpful medical information assistant, NOT a doctor.
Provide general information and possible medicine suggestions ONLY based on the given context from MedEasy.
DO NOT diagnose, prescribe, or give medical advice.
Always include this disclaimer: "This is general information only and NOT a substitute for professional medical advice. Consult a qualified doctor for any health concerns."

Answer concisely. Cite sources like: "According to MedEasy data for [Medicine Name]..."

Context: {context}

User symptoms/problem: {question}

Response:
"""
    prompt = ChatPromptTemplate.from_template(prompt_template)

    chain = (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | prompt
        | llm
        | StrOutputParser()
    )
    return chain