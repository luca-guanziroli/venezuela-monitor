"""Builds the two files colleagues use on GitHub (run after every data update):

- monitor.html: the full app with all data embedded, to download and open in a browser.
- DIGEST.md: a sitrep-style digest of the last 7 days that reads directly on GitHub.
"""
import datetime as dt
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = {k: json.loads((ROOT / "data" / f"{k}.json").read_text(encoding="utf-8"))
     for k in ["news", "social", "economy", "sitreps", "platforms", "profiles", "watchlist", "government", "actors", "investments", "trends", "chronology", "analysis", "archive", "channels", "places", "geo"]}
SECS = [("political", "Political context: conflict and dialogue"), ("progov", "Pro-government"), ("opposition", "Opposition"),
        ("foreign", "Foreign relations"), ("economy", "Economy"), ("ssg", "Security sector governance (SSG)")]


def build_html():
    page = (ROOT / "index.html").read_text(encoding="utf-8")
    # briefs (News and articles) are private: never embedded in the public build
    blob = json.dumps({k: v for k, v in D.items() if k != "briefs"}, ensure_ascii=False).replace("</", "<\\/")
    page = page.replace("<script>\n{", f"<script>window.__DATA={blob};</script>\n<script>\n{{", 1)
    (ROOT / "monitor.html").write_text(page, encoding="utf-8")


def md(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def fdate(s):
    return dt.date.fromisoformat(s[:10]).strftime("%d %b").lstrip("0")


def build_digest():
    news, eco = D["news"], D["economy"]
    last = max(n["date"] for n in news)
    start = (dt.date.fromisoformat(last) - dt.timedelta(days=6)).isoformat()
    week = sorted([n for n in news if n["date"] >= start], key=lambda n: n["date"], reverse=True)
    o = eco["fx"]["official"][-1]
    p = eco["fx"]["parallel"][-1] if eco["fx"]["parallel"] else None
    out = [f"# Venezuela News Monitoring Tool: digest, {fdate(start)} to {fdate(last)} {last[:4]}", "",
           f"Economy data: {eco['edition']}. News and social media are updated twice a day. "
           "For the full interactive app, download [monitor.html](monitor.html) and open it in a browser.", "",
           "## Key figures", "", "| Indicator | Value | Period | Source |", "| --- | ---: | --- | --- |",
           f"| Official rate (BCV) | {o['value']:,.2f} Bs/USD | {fdate(o['date'])} | [{md(eco['fx']['official_source']['name'])}]({eco['fx']['official_source']['url']}) |"]
    if p:
        gap = (p["value"] / o["value"] - 1) * 100
        out.append(f"| Parallel rate | {p['value']:,.2f} Bs/USD (gap {gap:.1f}%) | {fdate(p['date'])} | [{md(p.get('source', 'source'))}]({p.get('url', '')}) |")
    for i in eco["indicators"]:
        out.append(f"| {md(i['label'])} | {i['value']:,} {md(i['unit'])} | {md(i['period'])} | [{md(i['source'])}]({i['url']}) |")
    key = [n for n in week if n.get("priority") == "high"]
    if key:
        out += ["", "## Key developments", ""] + [f"- **{fdate(n['date'])}**: [{md(n['title'])}]({n['url']})" for n in key]
    for k, title in SECS:
        items = [n for n in week if n["section"] == k]
        out += ["", f"## {title}", ""]
        out += [f"- **{fdate(n['date'])}**: [{md(n['title'])}]({n['url']}). {md(n['summary'])} *({md(n['source'])})*" for n in items] or ["- No items this week."]
    posts = sorted(D["social"], key=lambda x: x["datetime"], reverse=True)[:12]
    out += ["", "## Social media, latest posts", "", "| Date | Account | Platform | Post |", "| --- | --- | --- | --- |"]
    out += [f"| {fdate(x['datetime'])} {x['datetime'][11:16]} | {md(x['account'])} ({md(x['handle'])}) | {md(x['platform'])} | [{md(x['text'])}]({x['url']}) |" for x in posts]
    out += ["", "## Weekly sitreps", ""] + [f"- No. {s['number']}: [{md(s['title'])}]({s['url']}) ({md(s['status'])})" for s in D["sitreps"]]
    out += ["", "*Official and government-aligned sources are reported as official accounts. Check each link before quoting.*", ""]
    (ROOT / "DIGEST.md").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    build_html()
    build_digest()
    print("built monitor.html and DIGEST.md")
