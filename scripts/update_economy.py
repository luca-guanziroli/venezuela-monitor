"""Twice-daily economy refresh, run by GitHub Actions (see .github/workflows/economy.yml).

Fetches the BCV official rate and the parallel rate (DolarAPI) and the Brent price
(Yahoo Finance chart API), then updates data/economy.json. Each source is optional:
a source that fails leaves its previous value untouched, and the run still succeeds.
Monthly indicators (inflation, oil output, food basket, wages) are updated by the
scheduled Claude run, which cites a source link for each value.
"""
import datetime as dt
import json
import pathlib
import sys
import urllib.request

PATH = pathlib.Path(__file__).resolve().parent.parent / "data" / "economy.json"
CARACAS = dt.timezone(dt.timedelta(hours=-4))
UA = {"User-Agent": "Mozilla/5.0 (venezuela-monitor)"}


def get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def upsert(series, date, value, **extra):
    row = {"date": date, "value": round(value, 4), **extra}
    for i, r in enumerate(series):
        if r["date"] == date:
            series[i] = row
            break
    else:
        series.append(row)
    series.sort(key=lambda r: r["date"])


def main():
    data = json.loads(PATH.read_text(encoding="utf-8"))
    now = dt.datetime.now(CARACAS)
    log = []

    try:
        rates = get_json("https://ve.dolarapi.com/v1/dolares")
        for r in rates:
            fuente = (r.get("fuente") or "").lower()
            val = r.get("promedio") or r.get("venta")
            if not val:
                continue
            date = (r.get("fechaActualizacion") or now.isoformat())[:10]
            if fuente == "oficial":
                upsert(data["fx"]["official"], date, float(val))
                log.append(f"official {val}")
            elif fuente == "paralelo":
                upsert(data["fx"]["parallel"], date, float(val),
                       source="DolarAPI (parallel)", url="https://ve.dolarapi.com/v1/dolares")
                log.append(f"parallel {val}")
    except Exception as e:  # keep previous values
        log.append(f"dolarapi failed: {e}")

    try:
        j = get_json("https://query1.finance.yahoo.com/v8/finance/chart/BZ=F?range=5d&interval=1d")
        meta = j["chart"]["result"][0]["meta"]
        price = float(meta["regularMarketPrice"])
        ts = dt.datetime.fromtimestamp(meta["regularMarketTime"], CARACAS)
        for ind in data["indicators"]:
            if ind["id"] == "brent":
                ind.update(value=round(price, 2), period=ts.strftime("%d %b %Y %H:%M") + " Caracas",
                           note="ICE Brent front-month futures", source="Yahoo Finance",
                           url="https://finance.yahoo.com/quote/BZ=F/")
        upsert(data.setdefault("brent", []), ts.strftime("%Y-%m-%d"), round(price, 2))
        log.append(f"brent {price}")
    except Exception as e:
        log.append(f"brent failed: {e}")

    data["updated"] = now.isoformat(timespec="minutes")
    data["edition"] = ("Morning" if now.hour < 12 else "Evening") + " update, " + now.strftime("%d %b %Y")
    PATH.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("; ".join(log))


if __name__ == "__main__":
    sys.exit(main())
