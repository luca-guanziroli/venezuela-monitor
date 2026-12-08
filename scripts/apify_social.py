"""Optional: Instagram and TikTok posts through Apify (free plan, about US$5 of credit a month).

Runs only when the APIFY_TOKEN secret is set in the repository (Settings > Secrets and variables > Actions).
Reads the Instagram and TikTok accounts from data/watchlist.json (capped to stay inside the free credit),
asks Apify's public scrapers for each account's latest posts, and merges them into data/channels.json,
where the Social media page shows them next to Telegram and YouTube.
"""
import datetime as dt
import json
import os
import pathlib
import re
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOKEN = os.environ.get("APIFY_TOKEN", "").strip()
MAX_IG, MAX_TT, PER_ACCOUNT = 12, 6, 3  # about 54 results a day: well inside the free monthly credit
ACTORS = {"Instagram": "apify~instagram-post-scraper", "TikTok": "clockworks~tiktok-scraper"}


def run(actor, payload):
    url = f"https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items?token={TOKEN}&timeout=240"
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read().decode())


def pick(d, *keys):
    for k in keys:
        cur = d
        for part in k.split("."):
            cur = cur.get(part) if isinstance(cur, dict) else None
        if cur:
            return cur
    return ""


def main():
    if not TOKEN:
        print("APIFY_TOKEN not set: skipping Instagram and TikTok")
        return
    wl = json.loads((ROOT / "data" / "watchlist.json").read_text(encoding="utf-8"))
    acc = {"Instagram": [], "TikTok": []}
    for g in wl["groups"]:
        for i in g["items"]:
            p = (i.get("platform") or "").lower()
            u = i.get("url") or ""
            m = re.search(r"(?:instagram\.com|tiktok\.com)/@?([\w.]+)", u)
            if not m:
                continue
            camp = "opposition" if re.search(r"oposici|opposition", g.get("group", ""), re.I) else \
                   "progov" if re.search(r"gobierno|government|chavis|psuv", g.get("group", ""), re.I) else "media"
            if p == "instagram" and len(acc["Instagram"]) < MAX_IG:
                acc["Instagram"].append((m.group(1), i["name"], camp))
            if p == "tiktok" and len(acc["TikTok"]) < MAX_TT:
                acc["TikTok"].append((m.group(1), i["name"], camp))
    path = ROOT / "data" / "channels.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    seen = {p["url"]: p for p in data["posts"]}
    data["channels"] = [c for c in data["channels"] if c["platform"] not in ACTORS]
    for platform, accounts in acc.items():
        if not accounts:
            continue
        names = [a[0] for a in accounts]
        payload = ({"username": names, "resultsLimit": PER_ACCOUNT} if platform == "Instagram"
                   else {"profiles": names, "resultsPerPage": PER_ACCOUNT, "shouldDownloadVideos": False})
        try:
            items = run(ACTORS[platform], payload)
            ok, err = True, ""
        except Exception as exc:
            items, ok, err = [], False, type(exc).__name__ + ": " + str(exc)[:120]
        meta = {a[0].lower(): a for a in accounts}
        for it in items:
            user = str(pick(it, "ownerUsername", "authorMeta.name", "username")).lower()
            url = pick(it, "url", "webVideoUrl")
            when = str(pick(it, "timestamp", "createTimeISO"))[:19]
            if not (url and when):
                continue
            a = meta.get(user, (user, user, "media"))
            seen[url] = {"datetime": when, "platform": platform, "account": a[1], "handle": "@" + a[0], "camp": a[2],
                         "text": str(pick(it, "caption", "text") or "(no caption)")[:600], "url": url}
        for h, name, camp in accounts:
            data["channels"].append({"platform": platform, "name": name, "handle": "@" + h, "camp": camp,
                                     "role": "Watchlist account", "url": f"https://www.{platform.lower()}.com/{'@' if platform == 'TikTok' else ''}{h}",
                                     "ok": ok, **({"error": err} if err else {}),
                                     "stored": sum(1 for p in seen.values() if p["platform"] == platform and p["handle"].lower() == "@" + h.lower())})
    cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=90)).strftime("%Y-%m-%dT%H:%M:%S")
    data["posts"] = sorted((p for p in seen.values() if p["datetime"] >= cutoff), key=lambda p: p["datetime"], reverse=True)
    note = " Instagram and TikTok through Apify's free plan, once a day."
    if note not in data["method"]:
        data["method"] += note
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Apify:", {k: len(v) for k, v in acc.items()})


if __name__ == "__main__":
    main()
