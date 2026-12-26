import os
import subprocess
import sys

import chromadb
import streamlit as st
from groq import Groq
from sentence_transformers import SentenceTransformer

EMBED_MODEL = "intfloat/multilingual-e5-small"
MODEL = st.secrets.get("MODEL", "openai/gpt-oss-20b")
MIN_SIM = float(st.secrets.get("MIN_SIM", 0.75))
TOP_K = int(st.secrets.get("TOP_K", 6))
API_KEY = st.secrets.get("GROQ_API_KEY")

NOT_FOUND = ("I could not find this information in the available IUB documents. "
             "Please contact the university office or try rephrasing your question.")

SYSTEM_PROMPT = """You are the document assistant for the Islamia University of Bahawalpur (IUB).
Rules:
1. Answer ONLY from the CONTEXT provided. Never use general knowledge or outside information.
2. If the answer is not in the CONTEXT, say only that this information was not found in the documents.
3. ALWAYS write the answer in English only. If the CONTEXT has Urdu text, translate it into English.
4. Write dates, fees, percentages, merit criteria and conditions exactly as they appear in the documents. Do not guess.
5. Mention the source in the answer in the format [file, page]."""


@st.cache_resource(show_spinner="Preparing documents (first run only, takes a few minutes)...")
def get_collection():
    if not os.path.exists("data/chroma"):
        subprocess.run([sys.executable, "download_selected.py"], check=True)
        subprocess.run([sys.executable, "ingest.py"], check=True)
    client = chromadb.PersistentClient(path="data/chroma")
    return client.get_collection("iub")


@st.cache_resource(show_spinner="Loading embedding model...")
def get_embedder():
    return SentenceTransformer(EMBED_MODEL)


def retrieve(q):
    emb = get_embedder().encode(["query: " + q], normalize_embeddings=True).tolist()
    res = get_collection().query(query_embeddings=emb, n_results=TOP_K)
    hits = []
    for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        if 1 - dist >= MIN_SIM:
            hits.append({"text": doc, "source": meta["source"], "page": meta["page"]})
    return hits


def answer(q):
    hits = retrieve(q)
    if not hits:
        return NOT_FOUND, []
    context = "\n\n---\n\n".join(f"[{h['source']}, page {h['page']}]\n{h['text']}" for h in hits)
    client = Groq(api_key=API_KEY)
    resp = client.chat.completions.create(
        model=MODEL, max_tokens=2500, temperature=0.1,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"CONTEXT:\n{context}\n\nQUESTION: {q}\n\nAnswer in English only."},
        ],
    )
    text = resp.choices[0].message.content or ""
    if "not found in the documents" in text.lower():
        return NOT_FOUND, []
    sources = sorted({f"{h['source']} p.{h['page']}" for h in hits})
    return text, sources


st.set_page_config(page_title="IUB Policy Assistant")
st.title("IUB Policy Assistant")
st.caption("Answers come only from the official documents of the Islamia University of Bahawalpur.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("sources"):
            st.caption("Sources: " + ", ".join(m["sources"]))

q = st.chat_input("Type your question here")
if q:
    st.session_state.messages.append({"role": "user", "content": q})
    with st.chat_message("user"):
        st.markdown(q)
    with st.chat_message("assistant"):
        with st.spinner("Searching the documents..."):
            text, sources = answer(q)
        st.markdown(text)
        if sources:
            st.caption("Sources: " + ", ".join(sources))
    st.session_state.messages.append({"role": "assistant", "content": text, "sources": sources})