from datetime import datetime


class BaseScraper:
    source_name = "Unknown"

    def scrape(self) -> list:
        raise NotImplementedError

    def clean(self, events: list) -> list:
        cleaned = []
        for e in events:
            if not e.get("title"):
                continue
            e["is_active"] = True
            e["deadline_passed"] = self.is_past(e.get("registration_deadline", ""))
            e["scraped_at"] = datetime.utcnow().isoformat()
            e["source"] = self.source_name
            if "tags" not in e:
                e["tags"] = []
            cleaned.append(e)
        return cleaned

    def is_past(self, date_str: str) -> bool:
        if not date_str:
            return False
        try:
            return datetime.strptime(date_str, "%Y-%m-%d") < datetime.utcnow()
        except Exception:
            return False

    def run(self) -> list:
        try:
            events = self.scrape()
            return self.clean(events)
        except Exception as e:
            print(f"[{self.source_name}] Scraper failed: {e}")
            return []
