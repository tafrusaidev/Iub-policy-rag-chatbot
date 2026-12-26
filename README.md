<div align="center">

# 🎓 IUB Policy Assistant

### Ask a question. Get an answer from official university documents, with the source and page number.

A Retrieval-Augmented Generation (RAG) chatbot for the policies and admission documents of **The Islamia University of Bahawalpur**.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector%20Store-FF6F61?style=for-the-badge)
![Groq](https://img.shields.io/badge/Groq-LLM%20API-F55036?style=for-the-badge)

[Features](#-features) • [How It Works](#-how-it-works) • [Quick Start](#-quick-start) • [Configuration](#️-configuration) • [API](#-api)

</div>

---

## 📌 Overview

Admission dates, fee structures and degree rules are often buried inside long PDFs. **IUB Policy Assistant** searches those documents for you and answers in plain English.

It is instructed to answer **only from the indexed documents**. When no relevant passage is found, it says so.

## ✨ Features

| | Feature | Description |
|---|---|---|
| 📚 | **Document-grounded answers** | No web search; the model is told to use only the retrieved text |
| 🔖 | **Source citations** | Answers point to the PDF file and page number |
| 🛑 | **Relevance threshold** | Weak matches are filtered out before reaching the model |
| 🌐 | **Multilingual retrieval** | Uses `multilingual-e5-small`; answers are written in English |
| 🕸️ | **PDF collection** | Crawl `iub.edu.pk` or download a selected list of documents |
| 🌓 | **Clean web interface** | Light and dark mode, adapts to mobile screens |

## 🧠 How It Works

```mermaid
flowchart LR
    A[IUB website] -->|download| B[PDF files]
    B -->|extract and chunk| C[Embeddings]
    C --> D[(ChromaDB)]
    E[User question] --> F[Similarity search]
    D --> F
    F -->|relevant passages| G[Groq LLM]
    F -->|no match| H[Not found message]
    G --> I[Answer with sources]
```

1. **Collect:** PDFs are downloaded from the university website.
2. **Index:** Text is split into chunks of about 900 characters with a 150-character overlap, then embedded and stored in ChromaDB.
3. **Retrieve:** The closest passages to your question are selected using cosine similarity.
4. **Answer:** The LLM writes a response from those passages only.

## 🚀 Quick Start

### Prerequisites

- Python 3.10 or newer
- A free API key from [Groq Console](https://console.groq.com/keys)

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/tafrusaidev/Iub-policy-rag-chatbot.git
cd Iub-policy-rag-chatbot

# 2. Create a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your environment file
copy .env.example .env         # Windows
# cp .env.example .env         # macOS / Linux
```

Open `.env` and replace `your_groq_key_here` with your own key.

### Build the Knowledge Base

```bash
python download_selected.py    # curated admission and fee documents
# python download_pdfs.py      # or crawl the university website
python ingest.py               # create the vector index
```

### Run

```bash
uvicorn app:app --reload
```

Open **http://127.0.0.1:8000** and start asking.

## 💬 Example Questions

- *What is the last date to apply for Fall 2026 admissions?*
- *What is the fee structure for new students?*
- *What are the eligibility requirements for MPhil programs?*

## ⚙️ Configuration

Set these in your `.env` file:

| Variable | Example value | Purpose |
|---|---|---|
| `GROQ_API_KEY` | `your_groq_key_here` | Your Groq API key |
| `MODEL` | `openai/gpt-oss-20b` | Groq model used to write answers |
| `MIN_SIM` | `0.75` | Minimum similarity for a passage to be used |
| `TOP_K` | `6` | Number of passages retrieved per question |

> **Tip:** If valid questions return "not found", lower `MIN_SIM` slightly. If unrelated passages appear, raise it.

## 🔌 API

**`POST /api/ask`**

```json
{ "question": "What are the MPhil eligibility requirements?" }
```

Response format:

```json
{
  "answer": "...",
  "sources": [
    { "source": "document.pdf", "page": 3, "score": 0.84 }
  ]
}
```

## 📂 Project Structure

```text
Iub-policy-rag-chatbot/
├── app.py                 # FastAPI server, retrieval and answering
├── ingest.py              # PDF extraction, chunking and indexing
├── download_pdfs.py       # Website crawler for PDFs
├── download_selected.py   # Downloads a curated list of PDFs
├── static/
│   └── index.html         # Chat interface
├── requirements.txt
└── .env.example
```

## ⚠️ Limitations

- Scanned (image-only) PDFs are not read, because OCR is not included.
- Tables in PDFs may not be extracted cleanly.
- Answers are only as current as the indexed documents. After adding PDFs, run `ingest.py` again and restart the server.

## 🗺️ Roadmap

- [ ] OCR support for scanned documents
- [ ] Better table extraction
- [ ] Follow-up questions with chat history
- [ ] Online deployment

## 📢 Disclaimer

This is an independent student project and is **not an official IUB service**. The model can make mistakes, so please confirm important dates, fees and eligibility rules with the university.

---

<div align="center">

Built by [**tafrusaidev**](https://github.com/tafrusaidev)

⭐ If you find this project useful, consider giving it a star.

</div>
