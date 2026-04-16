from apscheduler.schedulers.asyncio import AsyncIOScheduler

scheduler = AsyncIOScheduler()


def setup_scheduler():
    from scrapers.scraper_manager import run_all_scrapers
    from notifier import check_deadlines, archive_past_events

    # Scrape all platforms every 6 hours
    scheduler.add_job(
        run_all_scrapers,
        "interval",
        hours=6,
        id="scrape_all",
        name="Scrape All Platforms",
        replace_existing=True
    )

    # Check deadlines every day at 9 AM
    scheduler.add_job(
        check_deadlines,
        "cron",
        hour=9,
        minute=0,
        id="check_deadlines",
        name="Deadline Checker",
        replace_existing=True
    )

    # Archive past events daily at midnight
    scheduler.add_job(
        archive_past_events,
        "cron",
        hour=0,
        minute=0,
        id="archive_events",
        name="Archive Past Events",
        replace_existing=True
    )

    scheduler.start()
    print("[Scheduler] Started — scraping every 6h, deadline check at 9AM daily")
