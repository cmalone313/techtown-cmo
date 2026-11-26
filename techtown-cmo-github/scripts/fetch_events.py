#!/usr/bin/env python3
"""Pull every upcoming TechTown event (this year and beyond) into events.json.

Source: TechTown's public events feed (The Events Calendar REST API)
  https://techtowndetroit.org/wp-json/tribe/events/v1/events
Also merges data/manual-events.json, for things that live only on internal
calendars (e.g. a Venture313 pitch day not yet on the website).

Runs daily in GitHub Actions. Standard library only.
"""
import datetime as dt
import html
import json
import pathlib
import re
import sys
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = "https://techtowndetroit.org/wp-json/tribe/events/v1/events"
YEARS_AHEAD = 3      # how far into the future to pull
KEEP_PAST_DAYS = 14  # keep recent events so recap tasks still show

STREAM_RULES = [  # first match wins; checked against title + description
    ("labs",   r"\blab|life science|wet lab|biotech|research tenant"),
    ("gtm",    r"venture ?313|go[- ]to[- ]market|\bgtm\b|pitch|investor|accelerat"),
    ("ideate", r"start studio|ideation|prototyp|\bai\b|hackathon|student founder|demo day"),
    ("cowork", r"cowork|co-work|open house|member|office space|tour"),
    ("smb",    r"small business|\bshop\b|pop[- ]?up|start your business|retail|owner|entrepreneur"),
]
FLAGSHIP = r"showcase|demo day|pitch competition|summit|gala|signature|annual"


def strip(text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text or ""))).strip()


def classify(title, desc):
    hay = f"{title} {desc}".lower()
    stream = next((s for s, rx in STREAM_RULES if re.search(rx, hay)), "smb")
    tier = "flagship" if re.search(FLAGSHIP, hay) else "standard"
    return stream, tier


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


def fetch_all(start, end):
    params = {"start_date": f"{start} 00:00:00", "end_date": f"{end} 23:59:59",
              "per_page": 50, "status": "publish"}
    url = API + "?" + urllib.parse.urlencode(params)
    out = []
    while url:
        req = urllib.request.Request(url, headers={"User-Agent": "TechTown-CMO-sync/1.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
        out += data.get("events", [])
        url = data.get("next_rest_url")
    return out


def to_event(raw):
    title = strip(raw.get("title"))
    desc = strip(raw.get("excerpt") or raw.get("description"))[:280]
    start = raw.get("start_date", "")
    date, clock = start[:10], start[11:16]
    end_clock = (raw.get("end_date") or "")[11:16]
    venue = raw.get("venue") or {}
    if isinstance(venue, list):
        venue = venue[0] if venue else {}
    loc = ", ".join(x for x in [venue.get("venue"), venue.get("address"), venue.get("city")] if x)
    stream, tier = classify(title, desc)
    cats = " ".join(c.get("name", "") for c in raw.get("categories") or [])
    for s in ("cowork", "labs", "ideate", "gtm", "smb"):  # a category named after a stream wins
        if s in cats.lower():
            stream = s
    def t12(hm):
        if not hm:
            return ""
        h, m = map(int, hm.split(":"))
        return f"{(h % 12) or 12}:{m:02d} {'am' if h < 12 else 'pm'}"
    url = raw.get("url") or ""
    return {
        "id": f"{slug(title)}-{date}", "title": title, "date": date,
        "time": " – ".join(x for x in [t12(clock), t12(end_clock)] if x),
        "location": loc, "stream": stream, "tier": tier, "public": True,
        "source": "website", "url": url if url.startswith("https://") else "", "desc": desc,
    }


def main():
    today = dt.date.today()
    start = today - dt.timedelta(days=KEEP_PAST_DAYS)
    end = today.replace(year=today.year + YEARS_AHEAD)
    try:
        web = [to_event(e) for e in fetch_all(start, end)]
    except Exception as exc:  # keep yesterday's file rather than publish an empty runway
        print(f"Feed failed: {exc}", file=sys.stderr)
        return 1

    manual_path = ROOT / "data" / "manual-events.json"
    manual = json.loads(manual_path.read_text()) if manual_path.exists() else []
    merged = {e["id"]: e for e in web}
    for m in manual:
        if m.get("date", "") < start.isoformat():
            continue
        twin = next((k for k, e in merged.items()
                     if e["date"] == m["date"] and slug(e["title"])[:20] == slug(m["title"])[:20]), None)
        if twin:  # already public: keep website data, take the team's stream/tier overrides
            merged[twin].update({k: m[k] for k in ("stream", "tier") if k in m})
            merged[twin]["source"] = "website + team"
        else:
            merged[m["id"]] = {"public": False, "source": "team", "url": "", **m}

    events = sorted(merged.values(), key=lambda e: (e["date"], e["time"]))
    out = {
        "lastSync": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "sources": "techtowndetroit.org events feed + data/manual-events.json",
        "range": [start.isoformat(), end.isoformat()],
        "events": events,
    }
    (ROOT / "events.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(web)} website events, {len(events)} total, through {end}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
