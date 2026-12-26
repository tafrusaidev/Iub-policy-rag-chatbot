import os, re, time
from collections import deque
from urllib.parse import urljoin, urlparse, unquote
import requests
from bs4 import BeautifulSoup

SEEDS = [
    "https://www.iub.edu.pk/",
    # Add more pages here for admission
]
DOMAIN = "iub.edu.pk"
OUT_DIR = "data/pdfs"
MAX_PAGES = 300
MAX_DEPTH = 3
HEADERS = {"User-Agent": "Mozilla/5.0 (IUB-RAG-Student-Project)"}

os.makedirs(OUT_DIR, exist_ok=True)

def same_domain(url):
    host = urlparse(url).netloc.lower()
    return host == DOMAIN or host.endswith("." + DOMAIN)

def safe_name(url):
    name = unquote(os.path.basename(urlparse(url).path)) or "file.pdf"
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name)
    return name if name.lower().endswith(".pdf") else name + ".pdf"

def download(url):
    path = os.path.join(OUT_DIR, safe_name(url))
    if os.path.exists(path):
        return
    try:
        r = requests.get(url, headers=HEADERS, timeout=60)
        r.raise_for_status()
        if not r.content.startswith(b"%PDF"):
            return
        with open(path, "wb") as f:
            f.write(r.content)
        print("  [PDF saved]", path)
    except Exception as e:
        print("  [PDF failed]", url, e)

def main():
    seen, pdfs = set(), set()
    q = deque((s, 0) for s in SEEDS)
    pages = 0
    while q and pages < MAX_PAGES:
        url, depth = q.popleft()
        if url in seen:
            continue
        seen.add(url)
        try:
            r = requests.get(url, headers=HEADERS, timeout=30)
        except Exception as e:
            print("skip", url, e)
            continue
        ctype = r.headers.get("content-type", "")
        if "pdf" in ctype or url.lower().endswith(".pdf"):
            pdfs.add(url)
            continue
        if "html" not in ctype:
            continue
        pages += 1
        print(f"[{pages}] {url}")
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.find_all("a", href=True):
            link = urljoin(url, a["href"]).split("#")[0]
            if not same_domain(link):
                continue
            if link.lower().endswith(".pdf"):
                pdfs.add(link)
            elif depth < MAX_DEPTH and link not in seen:
                q.append((link, depth + 1))
        time.sleep(0.5)

    print(f"\n{len(pdfs)} PDF links found. Downloading...")
    for p in sorted(pdfs):
        download(p)
    print("Done. Now run: python ingest.py")

if __name__ == "__main__":
    main()