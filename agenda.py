"""Serve the Kindle agenda from this Mac."""
import argparse
from datetime import date, datetime, time, timedelta
from getpass import getpass
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from threading import Lock
from time import monotonic
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parent
CONFIG = Path.home() / ".config" / "kindle-agenda" / "calendar.json"
REFRESH = 300
MAX_FEED = 16 * 1024 * 1024


def configure():
    url = getpass("Outlook ICS link (hidden): ").strip()
    target = urlsplit(url)
    if target.scheme != "https" or not target.hostname or target.username or target.password:
        raise SystemExit("Enter the HTTPS ICS subscription link from Outlook.")
    timezone = input("Agenda time zone [America/Chicago]: ").strip() or "America/Chicago"
    try:
        ZoneInfo(timezone)
    except ZoneInfoNotFoundError:
        raise SystemExit("Use a time zone such as America/Chicago or Europe/London.") from None
    CONFIG.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = CONFIG.with_suffix(".tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "w") as handle:
            json.dump({"url": url, "timezone": timezone}, handle)
        temporary.replace(CONFIG)
    finally:
        temporary.unlink(missing_ok=True)
    print("Calendar settings saved. Run the server to open the agenda.")


def boundary(day, zone):
    return datetime.combine(day, time.min, zone)


def calendar_days(calendar, now):
    import recurring_ical_events

    zone = now.tzinfo
    today = now.date()
    days = [today + timedelta(days=offset) for offset in range(3)]
    grouped = [[], [], []]
    # Include adjacent dates to cover feeds whose event zone differs from the display zone.
    occurrences = recurring_ical_events.of(calendar).between(
        boundary(today - timedelta(days=1), zone),
        boundary(today + timedelta(days=4), zone),
    )
    for event in occurrences:
        if str(event.get("STATUS", "")).upper() == "CANCELLED":
            continue
        start = event.decoded("DTSTART")
        end = event.decoded("DTEND") if "DTEND" in event else start
        title = " ".join(str(event.get("SUMMARY", "")).split()) or "Untitled event"
        all_day = not isinstance(start, datetime)
        if all_day:
            end = max(end, start + timedelta(days=1))
            for day, entries in zip(days, grouped):
                if start <= day < end:
                    entries.append((boundary(day, zone), 0, title, "All day", False))
            continue
        start = start.replace(tzinfo=start.tzinfo or zone).astimezone(zone)
        end = end.replace(tzinfo=end.tzinfo or zone).astimezone(zone)
        if end < now and start < now:
            continue
        active = start.timestamp() <= now.timestamp() < end.timestamp()
        for day, entries in zip(days, grouped):
            first = boundary(day, zone)
            last = boundary(day + timedelta(days=1), zone)
            if start >= last or end < first or (end == first and start < first):
                continue
            begins = start.strftime("%H:%M") if start >= first else "Continues"
            ends = end.strftime("%H:%M") if end < last else ("24:00" if end == last else "Overnight")
            label = begins if start == end else f"{begins} – {ends}"
            entries.append((max(start, first), 1, title, label, active and day == today))
    return [(day, sorted(entries)) for day, entries in zip(days, grouped)]


def sample_days(today):
    sample = [
        [("Dinner reservation", "18:30 – 19:45"), ("Read and unwind", "20:30 – 21:00")],
        [("Morning walk", "07:30 – 08:15"), ("Coffee with Alex", "10:00 – 10:45"),
         ("Pick up groceries", "13:15 – 14:00"), ("Dinner with friends", "18:00 – 19:30")],
        [("Family visit", "All day"), ("Plan the week", "16:00 – 16:30")],
    ]
    return [(today + timedelta(days=index), [(None, None, title, times, False) for title, times in rows])
            for index, rows in enumerate(sample)]


class OutlookFeed:
    def __init__(self, url):
        self.url = url
        self.calendar = None
        self.last_attempt = float("-inf")
        self.last_success = None
        self.failed = False
        self.lock = Lock()

    def agenda(self, now, refresh=None):
        from icalendar import Calendar

        with self.lock:
            minimum_age = 10 if refresh == "refresh" else REFRESH
            if refresh == "scheduled" or monotonic() - self.last_attempt >= minimum_age:
                self.last_attempt = monotonic()
                try:
                    request = Request(self.url, headers={"Cache-Control": "no-cache"})
                    with urlopen(request, timeout=8) as response:
                        data = response.read(MAX_FEED + 1)
                    if len(data) > MAX_FEED:
                        raise ValueError("Oversized calendar")
                    calendar = Calendar.from_ical(data)
                    if calendar.name != "VCALENDAR":
                        raise ValueError("Expected a calendar")
                    calendar_days(calendar, now)
                    self.calendar = calendar
                    self.last_success = datetime.now(now.tzinfo)
                    self.failed = False
                except Exception:
                    self.failed = True
            if self.calendar is None:
                return [(now.date() + timedelta(days=index), []) for index in range(3)], "Calendar unavailable"
            stamp = self.last_success.strftime("%H:%M")
            status = f"Update failed · saved {stamp}" if self.failed else f"Outlook · {stamp}"
            return calendar_days(self.calendar, now), status


def render(days, status, unavailable=False):
    sections = []
    for index, (day, entries) in enumerate(days):
        label = ("Today", "Tomorrow", "Day 3")[index]
        date_label = f"{day:%a, %b} {day.day}"
        rows = []
        for _, _, title, times, active in entries:
            current = ' aria-current="time"' if active else ""
            rows.append(f'<li class="event"><span class="event-time"{current}>{escape(times)}</span>'
                        f'<span class="event-title">{escape(title)}</span></li>')
        empty = "Schedule unavailable" if unavailable else "No upcoming events"
        sections.append(f'''<section class="day" aria-labelledby="day-{index}">
<div class="day-head"><h2 id="day-{index}">{date_label}</h2><span class="day-label">{label}</span></div>
{f'<ol class="events">{"".join(rows)}</ol>' if rows else f'<p class="empty">{empty}</p>'}
<p class="more" hidden></p></section>''')
    template = (ROOT / "static" / "agenda.html").read_text()
    return (template.replace("{{refresh}}", str(REFRESH))
            .replace("{{status}}", escape(status))
            .replace("{{days}}", "".join(sections))).encode()


def handler_for(config):
    feed = OutlookFeed(config["url"]) if config else None
    zone = ZoneInfo(config["timezone"] if config else "America/Chicago")

    class AgendaHandler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            request = urlsplit(self.path)
            if request.path in ("/agenda.css", "/agenda.js"):
                content_type = "text/css" if request.path.endswith(".css") else "text/javascript"
                body = (ROOT / "static" / request.path[1:]).read_bytes()
            elif request.path == "/":
                now = datetime.now(zone)
                days, status = feed.agenda(now, request.query) if feed else (
                    sample_days(now.date()), "Sample agenda"
                )
                content_type = "text/html"
                body = render(days, status, bool(feed and feed.calendar is None))
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", content_type + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

    return AgendaHandler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--connect", action="store_true", help="Save the Outlook ICS link and time zone")
    parser.add_argument("--demo", action="store_true", help="Show sample data even if Outlook is configured")
    parser.add_argument("--bind", default="0.0.0.0", help="Network interface address")
    parser.add_argument("--port", default=8765, type=int)
    args = parser.parse_args()
    if args.connect:
        configure()
        return
    config = json.loads(CONFIG.read_text()) if CONFIG.exists() and not args.demo else None
    if config:
        try:
            import icalendar
            import recurring_ical_events
        except ImportError:
            raise SystemExit("Install the Outlook dependencies with pip install -r requirements.txt.") from None
    handler = handler_for(config)
    with ThreadingHTTPServer((args.bind, args.port), handler) as server:
        print(f"Mac preview: http://127.0.0.1:{server.server_port}/", flush=True)
        print(f"Kindle address: http://<Mac Wi-Fi IP>:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
