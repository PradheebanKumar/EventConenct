import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.base_scraper import BaseScraper
from datetime import datetime


class KaggleScraper(BaseScraper):
    source_name = "Kaggle"

    def scrape(self) -> list:
        events = []
        try:
            # Set credentials from environment before importing kaggle
            username = os.getenv("KAGGLE_USERNAME", "")
            key = os.getenv("KAGGLE_KEY", "")

            if not username or not key:
                print("[Kaggle] KAGGLE_USERNAME or KAGGLE_KEY not set in .env — skipping")
                return []

            # Kaggle package reads from env vars KAGGLE_USERNAME and KAGGLE_KEY
            os.environ["KAGGLE_USERNAME"] = username
            os.environ["KAGGLE_KEY"] = key

            from kaggle.api.kaggle_api_extended import KaggleApi
            api = KaggleApi()
            api.authenticate()

            competitions = api.competitions_list(
                sort_by="recentlyCreated",
                category="all",
                search="",
                page=1
            )

            print(f"[Kaggle] Got {len(competitions)} competitions")

            for c in competitions:
                try:
                    title = str(c.title) if c.title else ""
                    if not title:
                        continue

                    deadline = ""
                    if c.deadline:
                        try:
                            deadline = c.deadline.strftime("%Y-%m-%d")
                        except Exception:
                            deadline = str(c.deadline)[:10]

                    reward = str(c.reward) if c.reward else ""
                    category = str(c.category) if c.category else ""

                    tags = ["Data Science", "Machine Learning", "Kaggle"]
                    cat_lower = category.lower()
                    if "vision" in cat_lower or "image" in cat_lower:
                        tags.append("Computer Vision")
                    if "nlp" in cat_lower or "language" in cat_lower:
                        tags.append("NLP")
                    if "tabular" in cat_lower:
                        tags.append("Tabular Data")
                    if "featured" in cat_lower or "research" in cat_lower:
                        tags.append("Research")

                    desc = f"Kaggle {category} competition"
                    if reward:
                        desc += f" | Prize: {reward}"

                    ref = str(c.ref) if c.ref else ""
                    link = f"https://www.kaggle.com/competitions/{ref}" if ref else "https://www.kaggle.com/competitions"

                    events.append({
                        "title": title,
                        "description": desc,
                        "type": "Competition",
                        "tags": tags,
                        "city": "Online",
                        "mode": "online",
                        "registration_deadline": deadline,
                        "event_date": deadline,
                        "registration_link": link,
                        "source_id": f"kaggle_{ref or abs(hash(title))}",
                        "organizer": "Kaggle"
                    })

                except Exception as ex:
                    print(f"[Kaggle] Item error: {ex}")
                    continue

        except ImportError:
            print("[Kaggle] kaggle package not installed — run: pip install kaggle")
        except Exception as e:
            print(f"[Kaggle] Scraper error: {e}")

        print(f"[Kaggle] Total collected: {len(events)}")
        return events
