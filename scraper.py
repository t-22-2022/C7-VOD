import os
import json
import requests
from bs4 import BeautifulSoup

# ==========================================
# CONFIGURATION
# ==========================================

SOURCE_URL = os.environ.get("SOURCE_URL", "")

TIMEOUT = 30
OUTPUT_FILE = "database.json"

# ==========================================
# HELPER
# ==========================================

def get_text(element, selector):
    tag = element.select_one(selector)
    return tag.get_text(" ", strip=True) if tag else ""

# ==========================================
# METADATA PARSER
# ==========================================

def parse_drama(html):

    soup = BeautifulSoup(html, "html.parser")

    title = get_text(soup, "h1.entry-title")

    if not title:
        raise ValueError("Drama title not found")

    metadata = {}

    for item in soup.select(".spe > span"):

        text = item.get_text(" ", strip=True)

        if ":" in text:
            key, value = text.split(":", 1)
            metadata[key.strip()] = value.strip()

    episodes = []

    for item in soup.select(".eplister > ul > li"):

        number = get_text(item, ".epl-num")

        if not number.isdigit():
            continue

        episodes.append({
            "number": int(number),
            "title": get_text(item, ".epl-title"),
            "date": get_text(item, ".epl-date")
        })

    episodes.sort(key=lambda ep: ep["number"])

    return {
        "title": title,
        "status": metadata.get("Status", "Unknown"),
        "metadata": metadata,
        "genre": get_text(soup, ".genxed"),
        "total_available": len(episodes),
        "latest_episode": max(
            (ep["number"] for ep in episodes),
            default=0
        ),
        "episodes": episodes
    }

# ==========================================
# MAIN
# ==========================================

def main():

    print("[INFO] C7-VOD Metadata Scraper")

    if not SOURCE_URL:
        raise SystemExit("[ERROR] SOURCE_URL missing")

    try:
        response = requests.get(
            SOURCE_URL,
            timeout=TIMEOUT
        )
        response.raise_for_status()

        except requests.RequestException as e:

        print("[DEBUG] Error type:", type(e).__name__)

        if e.response is not None:
            print("[DEBUG] HTTP Status:", e.response.status_code)

        raise SystemExit("[ERROR] Source request failed")

    drama = parse_drama(response.text)

    print("[OK] Title:", drama["title"])
    print("[OK] Status:", drama["status"])
    print("[OK] Episodes:", drama["total_available"])
    print("[OK] Latest:", drama["latest_episode"])

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(
            drama,
            f,
            indent=4,
            ensure_ascii=False
        )

    print("[OK] Database generated")


if __name__ == "__main__":
    main()
