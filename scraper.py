import os
import json
import requests
from bs4 import BeautifulSoup

# ==========================================
# CONFIGURATION
# ==========================================

NAME = "C7-VOD Metadata Scraper"

SOURCE_URL = os.environ.get("SOURCE_URL", "").strip()

TIMEOUT = 30

OUTPUT_FILE = "database.json"

# ==========================================
# HELPER FUNCTION
# ==========================================

def get_text(element, selector):
    tag = element.select_one(selector)

    if tag:
        return tag.get_text(" ", strip=True)

    return ""

# ==========================================
# FETCH SOURCE
# ==========================================

def fetch_source():

    if not SOURCE_URL:
        raise SystemExit("[ERROR] SOURCE_URL missing")

    print("[INFO] Connecting to source...")

    try:
        response = requests.get(
            SOURCE_URL,
            timeout=TIMEOUT
        )

        print("[DEBUG] HTTP Status:", response.status_code)

        response.raise_for_status()

        print("[OK] Source connected")
        print("[DEBUG] Response size:", len(response.content))

        return response.text

    except requests.RequestException as e:

        print("[DEBUG] Error type:", type(e).__name__)

        if e.response is not None:
            print("[DEBUG] HTTP Status:", e.response.status_code)

        raise SystemExit("[ERROR] Source request failed")

# ==========================================
# DRAMA METADATA PARSER
# ==========================================

def parse_drama(html):

    soup = BeautifulSoup(html, "html.parser")

    # DRAMA TITLE

    title = get_text(soup, "h1.entry-title")

    if not title:
        raise SystemExit("[ERROR] Drama title not found")

    # DRAMA ID

    article = soup.select_one("article[id]")

    drama_id = article.get("id", "") if article else ""

    # METADATA

    metadata = {}

    for item in soup.select(".spe > span"):

        text = item.get_text(" ", strip=True)

        if ":" in text:

            key, value = text.split(":", 1)

            metadata[key.strip()] = value.strip()

    # GENRE

    genre = get_text(soup, ".genxed")

    # EPISODE LIST

    episodes = []

    for item in soup.select(".eplister > ul > li"):

        number = get_text(item, ".epl-num")

        if not number.isdigit():
            continue

        episode = {
            "number": int(number),
            "title": get_text(item, ".epl-title"),
            "date": get_text(item, ".epl-date")
        }

        episodes.append(episode)

    # REMOVE DUPLICATE EPISODES

    unique_episodes = {}

    for episode in episodes:

        unique_episodes[episode["number"]] = episode

    episodes = list(unique_episodes.values())

    # SORT EPISODES

    episodes.sort(key=lambda ep: ep["number"])

    # LATEST EPISODE

    latest_episode = max(
        (ep["number"] for ep in episodes),
        default=0
    )

    # RETURN DATABASE

    return {
        "drama_id": drama_id,
        "title": title,
        "status": metadata.get("Status", "Unknown"),
        "metadata": metadata,
        "genre": genre,
        "total_available": len(episodes),
        "latest_episode": latest_episode,
        "episodes": episodes
    }

# ==========================================
# SAVE DATABASE
# ==========================================

def save_database(data):

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:

        json.dump(
            data,
            f,
            indent=4,
            ensure_ascii=False
        )

    print("[OK] Database generated:", OUTPUT_FILE)

# ==========================================
# MAIN
# ==========================================

def main():

    print("=" * 45)
    print(NAME)
    print("=" * 45)

    html = fetch_source()

    drama = parse_drama(html)

    print("[OK] Drama ID:", drama["drama_id"])
    print("[OK] Title:", drama["title"])
    print("[OK] Status:", drama["status"])
    print("[OK] Genre:", drama["genre"])
    print("[OK] Episodes:", drama["total_available"])
    print("[OK] Latest:", drama["latest_episode"])

    save_database(drama)

    print("=" * 45)
    print("[SUCCESS] Scraper completed")
    print("=" * 45)

# ==========================================
# START SCRIPT
# ==========================================

if __name__ == "__main__":
    main()
