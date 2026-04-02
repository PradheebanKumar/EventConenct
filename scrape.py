import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from typing import List

BASE_URL = "https://www.knowafest.com/"
SCRAPE_URL = "https://www.knowafest.com/explore/events"

def scrape_knowafest_featured() -> List[dict]:
    """Scrapes featured tech events from Knowafest."""
    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        resp = requests.get(SCRAPE_URL, headers=headers, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        print("Error scraping Knowafest:", e)
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    events = []

    for card in soup.select("a.card.card-ghost.card-transition-zoom.h-100"):
        type_el = card.select_one("span.badge")
        event_type = type_el.get_text(strip=True) if type_el else "Hackathon"

        title_el = card.select_one("p.card-text")
        title = title_el.get_text(strip=True) if title_el else "No Title"

        first_p = card.select_one("div.card-body > p")
        city = "Online"
        date = "TBD"
        if first_p:
            if len(first_p.contents) > 0:
                 try:
                     city = first_p.contents[0].strip().replace('"', "")
                 except:
                     pass
            span_date = first_p.select_one("span.fs-6.fw-bold.text-primary")
            if span_date:
                date = span_date.get_text(strip=True)

        href = card.get("href", "")
        link = urljoin(BASE_URL, href)

        events.append({
            "title": title,
            "description": f"{event_type} happening in {city}",
            "type": event_type,
            "city": city,
            "date": date,
            "link": link,
            "tags": [event_type]
        })

    print(f"Scraped {len(events)} events from Knowafest for live data proof.")
    return events

if __name__ == "__main__":
    evs = scrape_knowafest_featured()
    for e in evs[:3]:
        print(e)
