from database import users_col, events_col, notifications_col
from datetime import datetime, timedelta


def _is_valid_deadline(deadline: str) -> bool:
    if not deadline or not isinstance(deadline, str):
        return False
    try:
        datetime.strptime(deadline, "%Y-%m-%d")
        return True
    except Exception:
        return False


async def create_notification(user_email: str, event_id: str, notif_type: str, message: str):
    # Avoid duplicate notifications of the same type for same event
    existing = await notifications_col.find_one({
        "user_email": user_email,
        "event_id": event_id,
        "type": notif_type
    })
    if existing:
        return

    notif = {
        "user_email": user_email,
        "event_id": event_id,
        "type": notif_type,
        "message": message,
        "read": False,
        "created_at": datetime.utcnow().isoformat()
    }
    await notifications_col.insert_one(notif)


async def notify_matched_users(event: dict):
    """Called when a new event is scraped. Notifies users whose projects match."""
    try:
        from recommender import bert_model, get_event_text
        from sentence_transformers import util

        event_text = get_event_text(event)
        event_embedding = bert_model.encode(event_text, convert_to_tensor=True)

        users = await users_col.find({"notification_prefs.new_matches": True}).to_list(10000)

        for user in users:
            for project in user.get("projects", []):
                query = project["title"] + " " + " ".join(project.get("interests", []))
                query_embedding = bert_model.encode(query, convert_to_tensor=True)
                score = util.cos_sim(query_embedding, event_embedding).item()

                if score >= 0.30:
                    message = (
                        f"New event matches your project '{project['title']}': "
                        f"{event['title']} — {round(score * 100)}% match"
                    )
                    await create_notification(
                        user["email"],
                        str(event.get("_id", "")),
                        "new_match",
                        message
                    )
                    break
    except Exception as e:
        print(f"[Notifier] notify_matched_users error: {e}")


async def check_deadlines():
    """Run daily at 9 AM. Alert users about upcoming deadlines for their saved events."""
    try:
        from recommender import bert_model, get_event_text
        from sentence_transformers import util

        today = datetime.utcnow()

        for days_left in [7, 3, 1]:
            target_date = (today + timedelta(days=days_left)).strftime("%Y-%m-%d")

            events = await events_col.find({
                "registration_deadline": target_date,
                "is_active": True,
                "deadline_passed": False
            }).to_list(200)

            for event in events:
                event_text = get_event_text(event)
                event_embedding = bert_model.encode(event_text, convert_to_tensor=True)

                pref_key = f"notification_prefs.deadline_{days_left}days"
                users = await users_col.find({pref_key: True}).to_list(10000)

                for user in users:
                    # Check saved events first (higher priority)
                    event_id_str = str(event["_id"])
                    if event_id_str in user.get("saved_events", []):
                        day_word = "day" if days_left == 1 else "days"
                        message = (
                            f"⏰ {days_left} {day_word} left to register for saved event: "
                            f"'{event['title']}' — deadline {target_date}"
                        )
                        await create_notification(user["email"], event_id_str, f"deadline_{days_left}", message)
                        continue

                    # Also check project matches
                    for project in user.get("projects", []):
                        query = project["title"] + " " + " ".join(project.get("interests", []))
                        query_embedding = bert_model.encode(query, convert_to_tensor=True)
                        score = util.cos_sim(query_embedding, event_embedding).item()

                        if score >= 0.25:
                            day_word = "day" if days_left == 1 else "days"
                            message = (
                                f"⏰ {days_left} {day_word} left: '{event['title']}' "
                                f"matches your project '{project['title']}'"
                            )
                            await create_notification(
                                user["email"], event_id_str, f"deadline_{days_left}", message
                            )
                            break

        print(f"[Notifier] Deadline check complete")
    except Exception as e:
        print(f"[Notifier] check_deadlines error: {e}")


async def archive_past_events(delete_immediately: bool = False):
    """Archive expired events. Manual runs can also hard-delete them immediately."""
    try:
        today = datetime.utcnow().strftime("%Y-%m-%d")

        # Keep no-deadline or malformed-deadline events active, but mark them explicitly.
        unknown_result = await events_col.update_many(
            {
                "$or": [
                    {"registration_deadline": {"$exists": False}},
                    {"registration_deadline": None},
                    {"registration_deadline": ""},
                    {"registration_deadline": {"$not": {"$regex": r"^\d{4}-\d{2}-\d{2}$"}}},
                ]
            },
            {
                "$set": {
                    "deadline_unknown": True,
                    "deadline_passed": False,
                }
            }
        )
        if unknown_result.modified_count:
            print(f"[Archive] Flagged {unknown_result.modified_count} events with unknown deadlines")

        # Mark as deadline passed
        result = await events_col.update_many(
            {
                "registration_deadline": {
                    "$regex": r"^\d{4}-\d{2}-\d{2}$",
                    "$lt": today,
                },
                "deadline_passed": False,
                "is_active": True
            },
            {
                "$set": {
                    "deadline_passed": True,
                    "is_active": False,
                    "deadline_unknown": False,
                    "archived_at": datetime.utcnow().isoformat()
                }
            }
        )
        print(f"[Archive] Marked {result.modified_count} events as deadline passed")

        if delete_immediately:
            immediate_delete = await events_col.delete_many({
                "deadline_passed": True,
                "registration_deadline": {
                    "$regex": r"^\d{4}-\d{2}-\d{2}$",
                    "$lt": today,
                }
            })
            print(f"[Archive] Immediately deleted {immediate_delete.deleted_count} expired events")
            return

        # Hard delete events that have been archived for more than 7 days
        cutoff = (datetime.utcnow() - timedelta(days=7)).isoformat()
        delete_result = await events_col.delete_many({
            "deadline_passed": True,
            "archived_at": {"$lt": cutoff, "$ne": None}
        })
        if delete_result.deleted_count:
            print(f"[Archive] Deleted {delete_result.deleted_count} events (>7 days past deadline)")

    except Exception as e:
        print(f"[Archive] archive_past_events error: {e}")


async def send_weekly_digest():
    """Run every Monday at 9 AM. Send top matched events for each user's projects."""
    try:
        from recommender import bert_model, get_event_text, get_label
        from sentence_transformers import util
        import torch

        users = await users_col.find({
            "notification_prefs.weekly_digest": True,
            "projects": {"$exists": True, "$ne": []}
        }).to_list(10000)

        sent_count = 0
        for user in users:
            try:
                events = await events_col.find({"is_active": True}).to_list(1000)
                if not events:
                    continue

                texts = [get_event_text(e) for e in events]
                event_embeddings = bert_model.encode(texts, convert_to_tensor=True)

                top_events = []
                seen_ids = set()

                for project in user.get("projects", [])[:3]:  # Top 3 projects
                    query = project["title"] + " " + " ".join(project.get("interests", []))
                    query_embedding = bert_model.encode(query, convert_to_tensor=True)
                    scores = util.cos_sim(query_embedding, event_embeddings)[0]
                    top = torch.topk(scores, k=min(3, len(events)))

                    for score, idx in zip(top[0], top[1]):
                        if score.item() >= 0.25:
                            event = events[idx.item()]
                            eid = str(event["_id"])
                            if eid not in seen_ids:
                                top_events.append((project["title"], event["title"], round(score.item() * 100)))
                                seen_ids.add(eid)

                if top_events:
                    lines = "\n".join([f"• {ev} ({score}% match for '{proj}')" for proj, ev, score in top_events[:5]])
                    message = f"📅 Weekly digest — Your top event matches this week:\n{lines}"
                    await create_notification(user["email"], "", "weekly_digest", message)
                    sent_count += 1

            except Exception as ue:
                print(f"[Digest] User {user.get('email')} error: {ue}")
                continue

        print(f"[Digest] Sent weekly digest to {sent_count} users")
    except Exception as e:
        print(f"[Digest] send_weekly_digest error: {e}")
