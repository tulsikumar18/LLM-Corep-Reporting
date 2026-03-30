from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import os
import json
import hashlib
import re
from datetime import datetime

# ===============================
# CONFIGURATION
# ===============================

SOURCE_NAME = "PRA_CRR3_SACCR"
CRR_URL = (
    "https://www.prarulebook.co.uk/"
    "pra-rules/counterparty-credit-risk-crr/13-02-2026"
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RAW_OUTPUT_PATH = os.path.join(
    BASE_DIR,
    "data",
    "raw",
    "latest_snapshot.html"
)

STRUCTURED_OUTPUT_PATH = os.path.join(
    BASE_DIR,
    "data",
    "processed",
    "latest_snapshot.json"
)

ARTICLE_PATTERN = r"Article\s+(\d+[A-Za-z]?)"
MODAL_PATTERN = r"\b(must|shall|required to)\b"
CONDITIONAL_PATTERN = r"\b(if|where|subject to|unless)\b"


# ===============================
# FETCH PAGE (JS RENDERED)
# ===============================

def fetch_page(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,   # 👈 Show browser (like testing)
            slow_mo=100       # 👈 Slow motion so you can see actions
        )

        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/120.0.0.0 Safari/537.36",
            locale="en-GB"
        )

        page = context.new_page()

        # Increase timeouts globally
        page.set_default_timeout(120000)
        page.set_default_navigation_timeout(120000)

        print("[INFO] Opening PRA Rulebook page...")

        page.goto(url, timeout=120000)

        # 🔥 Use domcontentloaded instead of networkidle
        page.wait_for_load_state("domcontentloaded", timeout=120000)

        # Scroll to bottom (lazy loading trigger)
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(3000)

        html = page.content()
        browser.close()

    return html

# ===============================
# HASH FUNCTION
# ===============================

def generate_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ===============================
# CLAUSE EXTRACTION
# ===============================

def extract_clauses_and_obligations(article_number, paragraphs):

    clauses = []
    clause_counter = 1

    for paragraph in paragraphs:

        clause_id = f"{article_number}_{clause_counter}"

        obligations = []
        obligation_type = None

        if re.search(MODAL_PATTERN, paragraph, re.IGNORECASE):

            if "calculate" in paragraph.lower():
                obligation_type = "CALCULATION"
            elif "report" in paragraph.lower():
                obligation_type = "REPORTING"
            else:
                obligation_type = "GENERAL"

            obligations.append({
                "obligation_text": paragraph,
                "obligation_type": obligation_type
            })

        clauses.append({
            "clause_id": clause_id,
            "text": paragraph,
            "contains_conditional": bool(
                re.search(CONDITIONAL_PATTERN, paragraph, re.IGNORECASE)
            ),
            "obligations": obligations
        })

        clause_counter += 1

    return clauses


# ===============================
# PARSE DOM
# ===============================



def parse_rules_from_dom(soup):

    structured_articles = []

    # Collect all article headers first
    article_headers = []

    for header in soup.find_all(["h2", "h3", "h4"]):
        heading_text = header.get_text(strip=True)
        if re.search(ARTICLE_PATTERN, heading_text):
            article_headers.append(header)

    for i, header in enumerate(article_headers):

        heading_text = header.get_text(strip=True)
        match = re.search(ARTICLE_PATTERN, heading_text)

        if not match:
            continue

        article_number = match.group(1)
        article_title = heading_text

        paragraphs = []

        # Determine boundary: stop at next article header
        next_header = article_headers[i + 1] if i + 1 < len(article_headers) else None

        current = header.find_next()

        while current and current != next_header:

            if current.name == "p":
                text = current.get_text(strip=True)

                # Filter noise
                if text and len(text) > 25:
                    paragraphs.append(text)

            current = current.find_next()

        # Prevent empty article saves
        if not paragraphs:
            continue

        full_text = " ".join(paragraphs)
        version_hash = generate_hash(full_text)
        clauses = extract_clauses_and_obligations(article_number, paragraphs)

        structured_articles.append({
            "source_id": SOURCE_NAME,
            "regulation": "CRR3",
            "article_number": article_number,
            "article_title": article_title,
            "source_url": CRR_URL,
            "effective_date": "13-02-2026",
            "retrieved_at": datetime.utcnow().isoformat(),
            "version_hash": version_hash,
            "clauses": clauses
        })

    return structured_articles

# ===============================
# SAVE SNAPSHOT
# ===============================

def save_snapshot(structured_articles, raw_html):

    os.makedirs(os.path.dirname(RAW_OUTPUT_PATH), exist_ok=True)
    os.makedirs(os.path.dirname(STRUCTURED_OUTPUT_PATH), exist_ok=True)

    # Save raw HTML
    with open(RAW_OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(raw_html)

    # Save structured JSON
    snapshot = {
        "metadata": {
            "source": SOURCE_NAME,
            "retrieved_at": datetime.utcnow().isoformat(),
            "total_articles": len(structured_articles)
        },
        "articles": structured_articles
    }

    with open(STRUCTURED_OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=4)

    print(f"[INFO] Raw snapshot saved → {RAW_OUTPUT_PATH}")
    print(f"[INFO] Structured snapshot saved → {STRUCTURED_OUTPUT_PATH}")


# ===============================
# MAIN SCRAPER ENTRY
# ===============================

def run_scraper():

    print("PRISM Scraper Starting...\n")

    html = fetch_page(CRR_URL)
    soup = BeautifulSoup(html, "html.parser")

    structured_articles = parse_rules_from_dom(soup)

    if not structured_articles:
        raise Exception("No articles detected. Parsing failed.")

    save_snapshot(structured_articles, html)

    print("\nScraping complete.")
    print(f"Articles scraped: {len(structured_articles)}")


if __name__ == "__main__":
    run_scraper()