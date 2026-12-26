import os
import requests

OUT_DIR = "data/pdfs"
HEADERS = {"User-Agent": "Mozilla/5.0"}

URLS = [
    "https://www.iub.edu.pk/uploads/2340/prospectus-2025/1771478325-prospectus-2025.pdf",
    "https://www.iub.edu.pk/uploads/2340/admission-fall-2026/1781030383-fall-2026.pdf",
    "https://iub.edu.pk/uploads/2340/31-aug/1788190556-fall-2026-ad2.pdf",
    "https://www.iub.edu.pk/uploads/765/webmaster-web/1767691846-1767685226-spring26-final.pdf",
    "https://www.iub.edu.pk/uploads/2340/admission-fall-2026/1781184799-final-mphil-and-phd-programs-advertisement-fall-2026.pdf",
    "https://www.iub.edu.pk/uploads/2340/admission-fall-2025/fee-fall-2025/1752586420-revised-fee-structure-fall-2025-for-new-intake-only.pdf",
    "https://www.iub.edu.pk/uploads/2340/admission-fall-2025/fee-fall-2025/1753163582-revised-fee-structure-fall-2025-for-underperforming.pdf",
]

os.makedirs(OUT_DIR, exist_ok=True)

for url in URLS:
    name = url.split("/")[-1]
    path = os.path.join(OUT_DIR, name)
    try:
        r = requests.get(url, headers=HEADERS, timeout=120)
        r.raise_for_status()
        if not r.content.startswith(b"%PDF"):
            print("[skip] not a PDF:", name)
            continue
        with open(path, "wb") as f:
            f.write(r.content)
        print("[saved]", name)
    except Exception as e:
        print("[failed]", name, e)

print("Done.")