import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer
import chromadb

load_dotenv()
EMBED_MODEL = "intfloat/multilingual-e5-small"
MODEL = os.getenv("MODEL", "llama-3.3-70b-versatile")
MIN_SIM = float(os.getenv("MIN_SIM", "0.75"))
TOP_K = int(os.getenv("TOP_K", "6"))
API_KEY = os.getenv("GROQ_API_KEY")

NOT_FOUND = ("I could not find this information in the available IUB documents. "
             "Please contact the university office or try asking the question in different words.")

SYSTEM_PROMPT = """You are the document assistant of The Islamia University of Bahawalpur (IUB).
Rules:
1. Answer only from the CONTEXT given below. Do not use your general knowledge or internet information at all.
2. If the answer is not present in the CONTEXT, just say that this information is not found in the documents.
3. ALWAYS write the answer in English only. Never use Urdu or any other language, even if the CONTEXT or the question contains Urdu text. If the CONTEXT has Urdu text, translate it into English.
4. Write dates, fees, percentages, merit, and conditions exactly as they are in the documents; do not guess.
5. Mention the source inside the answer in [file, page] format."""

embedder = SentenceTransformer(EMBED_MODEL)
collection = chromadb.PersistentClient(path="data/chroma").get_collection("iub")
llm = None
if API_KEY:
    from groq import Groq
    llm = Groq(api_key=API_KEY)

app = FastAPI(title="IUB Policy Chatbot")

class Ask(BaseModel):
    question: str

def retrieve(q):
    emb = embedder.encode(["query: " + q], normalize_embeddings=True).tolist()
    res = collection.query(query_embeddings=emb, n_results=TOP_K)
    hits = []
    for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        sim = 1 - dist
        if sim >= MIN_SIM:
            hits.append({"text": doc, "source": meta["source"], "page": meta["page"], "score": round(sim, 3)})
    return hits

@app.post("/api/ask")
def ask(body: Ask):
    q = body.question.strip()
    hits = retrieve(q)
    if not hits:
        return {"answer": NOT_FOUND, "sources": []}

    sources = [{"source": h["source"], "page": h["page"], "score": h["score"]} for h in hits]

    if llm is None:
        text = "\n\n".join(f"[{h['source']}, p.{h['page']}]\n{h['text']}" for h in hits[:3])
        return {"answer": text, "sources": sources}

    context = "\n\n---\n\n".join(f"[{h['source']}, page {h['page']}]\n{h['text']}" for h in hits)
    resp = llm.chat.completions.create(
        model=MODEL, max_tokens=2500, temperature=0.1,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"CONTEXT:\n{context}\n\nQUESTION: {q}\n\nAnswer in English only."},
        ],
    )
    answer = resp.choices[0].message.content or ""
    if "not found in the documents" in answer.lower():
        return {"answer": NOT_FOUND, "sources": []}
    return {"answer": answer, "sources": sources}

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def home():
    return FileResponse("static/index.html")