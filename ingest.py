import os, re, glob
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
import chromadb

PDF_DIR = "data/pdfs"
DB_DIR = "data/chroma"
EMBED_MODEL = "intfloat/multilingual-e5-small"
CHUNK_SIZE = 900
OVERLAP = 150

def clean(t):
    t = t.encode("utf-8", "ignore").decode("utf-8", "ignore")
    t = t.replace("\x00", " ")
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()

def chunk_text(text):
    text = clean(text)
    if len(text) <= CHUNK_SIZE:
        return [text] if text else []
    chunks, start = [], 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        if end < len(text):
            cut = max(text.rfind("\n", start, end), text.rfind(". ", start, end))
            if cut > start + CHUNK_SIZE // 2:
                end = cut + 1
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = end - OVERLAP
    return [c for c in chunks if len(c) > 40]

def main():
    pdfs = sorted(glob.glob(os.path.join(PDF_DIR, "*.pdf")))
    if not pdfs:
        raise SystemExit("No PDF found in data/pdfs.")
    model = SentenceTransformer(EMBED_MODEL)
    client = chromadb.PersistentClient(path=DB_DIR)
    try:
        client.delete_collection("iub")
    except Exception:
        pass
    col = client.create_collection("iub", metadata={"hnsw:space": "cosine"})

    total = 0
    for pdf in pdfs:
        name = os.path.basename(pdf)
        try:
            reader = PdfReader(pdf)
        except Exception as e:
            print("[skip]", name, e)
            continue
        docs, metas, ids = [], [], []
        for pno, page in enumerate(reader.pages, start=1):
            try:
                text = page.extract_text() or ""
            except Exception:
                text = ""
            for i, ch in enumerate(chunk_text(text)):
                docs.append(ch)
                metas.append({"source": name, "page": pno})
                ids.append(f"{name}-p{pno}-c{i}")
        if not docs:
            print(f"[warning] {name}: no text found (probably a scanned PDF, OCR needed)")
            continue
        embs = model.encode(["passage: " + d for d in docs],
                            normalize_embeddings=True, show_progress_bar=False).tolist()
        for i in range(0, len(docs), 500):
            col.add(documents=docs[i:i+500], embeddings=embs[i:i+500],
                    metadatas=metas[i:i+500], ids=ids[i:i+500])
        total += len(docs)
        print(f"[ok] {name}: {len(docs)} chunks")
    print(f"\nDone. {total} chunks indexed in total.")

if __name__ == "__main__":
    main()