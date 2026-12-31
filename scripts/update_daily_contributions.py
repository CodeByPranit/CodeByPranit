"""Update the active newspaper SVGs using the same GitHub calendar as city.py."""
import datetime as dt
import re
from pathlib import Path

ASSET = re.compile(r"assets/editorial/(chronicle-clean-blue-v\d+-(light|dark)\.svg)(?:\?v=\d{4}-\d{2}-\d{2})?")

def update_daily(data, root=None, today=None):
    root = Path(root) if root is not None else Path(__file__).resolve().parents[1]
    edition_date = today or dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date()
    today = today or dt.datetime.now(dt.timezone.utc).date()
    days = {}
    for week in data["weeks"]:
        for day in week["contributionDays"]:
            date = dt.date.fromisoformat(day["date"])
            count = day["contributionCount"]
            if not isinstance(count, int) or count < 0:
                raise ValueError("Invalid GitHub contribution count")
            if date <= today:
                days[date] = count
    if not days:
        raise ValueError("No dated contribution data")

    latest = max(days)
    window = [latest - dt.timedelta(days=i) for i in range(7)]
    if any(day not in days for day in window):
        raise ValueError("Incomplete seven-day GitHub calendar")
    total = sum(days[day] for day in window)
    rolling_total = data["total"]
    active_days = sum(count > 0 for count in days.values())
    inactive_days = len(days) - active_days
    if not isinstance(rolling_total, int) or not isinstance(active_days, int) or rolling_total < 0 or active_days < 0:
        raise ValueError("Invalid contribution totals")
    values = {
        "edition-day": edition_date.strftime("%A").upper(),
        "edition-date": edition_date.strftime("%d %B %Y").upper(),
        "daily-count": f"{days[latest]:,}",
        "daily-date": latest.strftime("%d %b %Y"),
        "weekly-count": f"{total:,} in the last 7 days",
        "total-count": f"{rolling_total:,}",
        "active-days": f"{active_days:,}",
        "inactive-days": f"{inactive_days:,}",
        "calendar-days": f"GitHub calendar · {len(days):,} days",
    }
    readme = root / "README.md"
    md = readme.read_text(encoding="utf-8")
    matched = {m.group(2): m.group(1) for m in ASSET.finditer(md)}
    if set(matched) != {"light", "dark"}:
        raise ValueError("Both active newspaper variants must be present")
    replacements = {}
    for mode in ("light", "dark"):
        path = root / "assets" / "editorial" / matched[mode]
        text = path.read_text(encoding="utf-8")
        for key, value in values.items():
            pattern = rf'(<text id="{key}"[^>]*>)[^<]*(</text>)'
            text, n = re.subn(pattern, lambda m: m.group(1) + value + m.group(2), text)
            if n != 1:
                raise ValueError(f"{key}: missing or duplicate in {path}")
        replacements[path] = text
    # The version parameter makes GitHub refresh the cached image once per date.
    md = ASSET.sub(lambda m: f"assets/editorial/{m.group(1)}?v={latest.isoformat()}", md)
    for path, text in replacements.items():
        path.write_text(text, encoding="utf-8")
    readme.write_text(md, encoding="utf-8")
    print(f"Daily newspaper: {latest} — {days[latest]} contributions, {total} in 7 days")
