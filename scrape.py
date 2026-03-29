import requests
from bs4 import BeautifulSoup

def scrape_dummy_events():
    url = "https://quotes.toscrape.com/"
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    resp = requests.get(url, headers=headers, timeout=10)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")

    events = []

    for i, q in enumerate(soup.select(".quote"), start=1):
        text_el = q.select_one(".text")
        author_el = q.select_one(".author")

        title = text_el.get_text(strip=True) if text_el else "No Title"
        description = f"Quote by {author_el.get_text(strip=True)}" if author_el else ""

        events.append({
            "id": i,
            "title": title,
            "description": description,
            "type": "Dummy Event",
            "date": "N/A",
            "link": url
        })

    return events

if __name__ == "__main__":
    evs = scrape_dummy_events()
    for e in evs[:5]:
        print(e)

