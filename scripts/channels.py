"""Collects public posts from Telegram channels and YouTube channels into data/channels.json.

Telegram: reads the public web preview https://t.me/s/<channel> (no login, no API key).
YouTube: resolves each @handle to its channel id, then reads the public RSS feed.
Keeps the last 90 days and merges with what is already stored. Standard library only.
Run by .github/workflows/channels.yml twice a day; can also be run by hand.
"""
import datetime as dt
import html
import json
import os
import pathlib
import re
import time
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "channels.json"
UA = {"User-Agent": "Mozilla/5.0 (compatible; news-monitor/1.0)", "Accept-Language": "es,en;q=0.8"}
KEEP_DAYS = 90
MAX_PER_CHANNEL = 200  # newest posts kept per channel, so busy channels do not swamp the file

# camp: progov | opposition | media | intl. filter: only keep items whose text matches (for broad channels).
TELEGRAM = [
    ("vtv_canal8", "VTV Canal 8", "progov", "State TV channel"),
    ("DrodriguezVen", "Delcy Rodríguez", "progov", "Acting President"),
    ("CancilleriaVE", "Cancillería de Venezuela", "progov", "Foreign ministry"),
    ("asambleaven", "Asamblea Nacional", "progov", "National Assembly"),
    ("mperezpirela", "Miguel Pérez Pirela", "progov", "La Iguana TV, pro-government commentator"),
    ("VenteVenezuela", "Vente Venezuela", "opposition", "María Corina Machado's party"),
    ("ComandoConVzla", "Comando Con Venezuela", "opposition", "Opposition campaign structure"),
    ("elpitazo", "El Pitazo", "media", "Independent media"),
    ("runrunes", "Runrun.es", "media", "Independent media"),
    ("DiarioTalCual", "TalCual", "media", "Independent media"),
    ("ELNACIONALVZLA", "El Nacional", "media", "Independent media"),
    ("CocuyoTelegram", "Efecto Cocuyo", "media", "Independent media"),
]
YOUTUBE = [
    ("VTVcanal8", "VTV", "progov", "State TV channel", None),
    ("ConElMazoDando4F", "Con el Mazo Dando", "progov", "Diosdado Cabello's programme", None),
    ("UCCc2H9_eNnU7ucq2n7Sh3Rg", "La Iguana TV", "progov", "Pro-government outlet", None),
    ("VenteVenezuela", "Vente Venezuela", "opposition", "María Corina Machado's party", None),
    ("elpitazo|ElPitazoTV|elpitazotv", "El Pitazo TV", "media", "Independent media", None),
    ("EfectoCocuyo", "Efecto Cocuyo", "media", "Independent media", None),
    ("NTN24", "NTN24", "intl", "Regional news channel", r"venezuel|caracas|delcy|machado|maduro|cabello"),
    ("teleSURtv|telesur|telesurtv", "teleSUR", "intl", "Regional state-funded channel", r"venezuel|caracas|delcy|maduro"),
]


def get(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def clean(s):
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"[ \t]+", " ", html.unescape(s)).strip()


def telegram(handle, name, camp, role):
    """Reads the newest page; pages back with ?before= while posts are within the window (more pages when BACKFILL=1)."""
    pages = int(os.environ.get("TG_PAGES", "60" if os.environ.get("BACKFILL") else "3"))
    cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%dT%H:%M:%S")
    posts, subs, before = [], None, None
    for _ in range(pages):
        page = get(f"https://t.me/s/{handle}" + (f"?before={before}" if before else ""))
        if "tgme_widget_message" not in page:
            if not posts:
                raise ValueError("no public preview")
            break
        if subs is None:
            subs = re.search(r'<span class="counter_value">([^<]+)</span>\s*<span class="counter_type">subscribers', page)
        got = parse_tg(page, handle, name, camp)
        if not got:
            break
        posts += got
        ids = [int(p["url"].rsplit("/", 1)[1]) for p in got if p["url"].rsplit("/", 1)[1].isdigit()]
        if not ids or min(p["datetime"] for p in got) < cutoff:
            break
        before = min(ids)
        time.sleep(0.6)
    return posts, (subs.group(1) if subs else "")


def parse_tg(page, handle, name, camp):
    posts = []
    for block in page.split('<div class="tgme_widget_message_wrap')[1:]:
        post = re.search(r'data-post="([^"]+)"', block)
        when = re.search(r'<time datetime="([^"]+)"', block)
        text = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', block, re.S)
        if not (post and when):
            continue
        t = clean(text.group(1)) if text else ""
        if not t:
            t = "(photo or video without caption)"
        posts.append({"datetime": when.group(1)[:19], "platform": "Telegram", "account": name, "handle": "@" + handle,
                      "camp": camp, "text": t[:600], "url": "https://t.me/" + post.group(1)})
    return posts


def channel_id(handle):
    if re.fullmatch(r"UC[\w-]{22}", handle):
        return handle
    last = None
    for h in handle.split("|"):  # alternatives, first that resolves wins
        try:
            page = get(f"https://www.youtube.com/@{h}")
        except Exception as exc:
            last = exc
            continue
        m = (re.search(r'"externalId":"(UC[\w-]{22})"', page)
             or re.search(r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"', page)
             or re.search(r'"browseId":"(UC[\w-]{22})"', page))
        if m:
            return m.group(1)
    raise ValueError(f"channel id not found ({last})")


def youtube(handle, name, camp, role, flt):
    cid = channel_id(handle)
    feed = get(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}")
    ns = {"a": "http://www.w3.org/2005/Atom", "media": "http://search.yahoo.com/mrss/"}
    root = ET.fromstring(feed)
    posts = []
    for e in root.findall("a:entry", ns):
        title = e.findtext("a:title", "", ns)
        desc = e.findtext("media:group/media:description", "", ns) or ""
        if flt and not re.search(flt, title + " " + desc, re.I):
            continue
        link = e.find("a:link", ns).get("href")
        posts.append({"datetime": e.findtext("a:published", "", ns)[:19], "platform": "YouTube", "account": name,
                      "handle": "@" + handle.split("|")[0] if not handle.startswith("UC") else name, "camp": camp, "text": title[:300], "url": link})
    return posts, ""


def main():
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"posts": []}
    seen = {p["url"]: p for p in old.get("posts", [])}
    channels = []
    jobs = [("Telegram", t, telegram, t[:4]) for t in TELEGRAM] + [("YouTube", y, youtube, y) for y in YOUTUBE]
    for platform, spec, fn, args in jobs:
        handle, name, camp, role = spec[:4]
        h0 = handle.split("|")[0]
        url = (f"https://t.me/s/{h0}" if platform == "Telegram" else
               f"https://www.youtube.com/channel/{h0}" if h0.startswith("UC") else f"https://www.youtube.com/@{h0}")
        disp = name if h0.startswith("UC") else "@" + h0
        row = {"platform": platform, "name": name, "handle": disp, "camp": camp, "role": role, "url": url}
        try:
            posts, subs = fn(*args)
            row.update(ok=True, fetched=len(posts), subscribers=subs)
            for p in posts:
                seen[p["url"]] = p
        except Exception as exc:  # keep going; the page shows which channels failed
            row.update(ok=False, error=type(exc).__name__ + ": " + str(exc)[:120])
        channels.append(row)
    channels += [c for c in old.get("channels", []) if c.get("platform") in ("Instagram", "TikTok")]  # kept from the Apify step
    cutoff = (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(days=KEEP_DAYS)).isoformat()
    posts, per = [], {}
    for p in sorted((p for p in seen.values() if p["datetime"] >= cutoff), key=lambda p: p["datetime"], reverse=True):
        k = (p["platform"], p["handle"])
        per[k] = per.get(k, 0) + 1
        if per[k] <= MAX_PER_CHANNEL:
            posts.append(p)
    for c in channels:
        c["stored"] = sum(1 for p in posts if p["handle"] == c["handle"] and p["platform"] == c["platform"])
    out = {"updated": dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%dT%H:%MZ"),
           "method": old.get("method", "") if "Apify" in old.get("method", "") else "Public Telegram web previews (t.me/s/) and YouTube RSS feeds, collected twice a day by GitHub Actions. Last 90 days kept.",
           "channels": channels, "posts": posts}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(posts)} posts; " + ", ".join(f"{c['handle']}({c['platform'][0]}):{'ok' if c['ok'] else 'fail'}" for c in channels))


if __name__ == "__main__":
    main()
