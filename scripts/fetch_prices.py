#!/usr/bin/env python3
"""Fetch latest Path of Exile 2 currency exchange rates from poe.ninja."""

import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone

USER_AGENT = "poe2-currency-calculator-github-pages/1.0"
LEAGUES_URL = "https://poe.ninja/poe2/api/economy/leagues"
OVERVIEW_URL = "https://poe.ninja/poe2/api/economy/exchange/current/overview?league={league}&type=Currency"


def fetch_json(url: str):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    leagues = fetch_json(LEAGUES_URL)
    if not isinstance(leagues, list) or not leagues:
        raise RuntimeError("No leagues returned from poe.ninja")

    league_id = leagues[0].get("id") or leagues[0].get("name")
    url = OVERVIEW_URL.format(league=urllib.parse.quote(str(league_id)))
    data = fetch_json(url)

    items_map = {it["id"]: it for it in data.get("items", []) if "id" in it}
    currencies = []
    for line in data.get("lines", []):
        cid = line.get("id")
        if not cid:
            continue
        it = items_map.get(cid, {})
        spark = line.get("sparkline") or {}
        currencies.append(
            {
                "id": cid,
                "name": it.get("name", cid),
                "category": it.get("category", "Currency"),
                "image": it.get("image", ""),
                "divineValue": line.get("primaryValue", 0),
                "volume": line.get("volumePrimaryValue", 0),
                "maxVolumeCurrency": line.get("maxVolumeCurrency", ""),
                "change7d": round(float(spark.get("totalChange") or 0), 1),
            }
        )

    currencies.sort(key=lambda x: x["volume"], reverse=True)

    payload = {
        "league": league_id,
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "poe.ninja",
        "core": data.get("core", {}),
        "currencies": currencies,
    }

    out_path = os.path.join(os.path.dirname(__file__), "..", "data", "prices.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Updated {out_path}: league={league_id}, count={len(currencies)}")
    for c in currencies[:10]:
        print(f"  {c['id']:24s} vol={c['volume']:8.1f} maxPair={c['maxVolumeCurrency']}")


if __name__ == "__main__":
    main()
