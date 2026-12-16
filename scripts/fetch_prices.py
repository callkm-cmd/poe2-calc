#!/usr/bin/env python3
"""Fetch latest Path of Exile 2 currency rates (poe.ninja) and real pair volumes (official GGG Exchange API)."""

import gzip
import json
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

USER_AGENT = "poe2-currency-calculator-github-pages/1.1"
LEAGUES_URL = "https://poe.ninja/poe2/api/economy/leagues"
OVERVIEW_URL = "https://poe.ninja/poe2/api/economy/exchange/current/overview?league={league}&type=Currency"
GGG_EXCHANGE_URL = "https://web.poecdn.com/api/currency-exchange/poe2/{ts}"

# Mapping between poe.ninja currency IDs and official GGG Currency Exchange Metadata paths
NINJA_TO_GGG = {
    "divine": "Metadata/Items/Currency/CurrencyModValues",
    "exalted": "Metadata/Items/Currency/CurrencyAddModToRare",
    "greater-exalted-orb": "Metadata/Items/Currency/CurrencyAddModToRare2",
    "perfect-exalted-orb": "Metadata/Items/Currency/CurrencyAddModToRare3",
    "chaos": "Metadata/Items/Currency/CurrencyRerollRare",
    "greater-chaos-orb": "Metadata/Items/Currency/CurrencyRerollRare2",
    "perfect-chaos-orb": "Metadata/Items/Currency/CurrencyRerollRare3",
    "mirror": "Metadata/Items/Currency/CurrencyDuplicate",
    "hinekoras-lock": "Metadata/Items/Currency/CurrencyHinekorasLock",
    "lesser-jewellers-orb": "Metadata/Items/Currency/CurrencyAddSkillGemSocket3",
    "greater-jewellers-orb": "Metadata/Items/Currency/CurrencyAddSkillGemSocket4",
    "perfect-jewellers-orb": "Metadata/Items/Currency/CurrencyAddSkillGemSocket5",
    "annul": "Metadata/Items/Currency/CurrencyRemoveMod",
    "fracturing-orb": "Metadata/Items/Currency/CurrencyFractureRare",
    "chance": "Metadata/Items/Currency/CurrencyUpgradeRandomly",
    "chance-shard": "Metadata/Items/Currency/CurrencyUpgradeRandomlyShard",
    "alch": "Metadata/Items/Currency/CurrencyUpgradeToRare",
    "vaal": "Metadata/Items/Currency/CurrencyCorrupt",
    "regal": "Metadata/Items/Currency/CurrencyUpgradeMagicToRare",
    "greater-regal-orb": "Metadata/Items/Currency/CurrencyUpgradeMagicToRare2",
    "perfect-regal-orb": "Metadata/Items/Currency/CurrencyUpgradeMagicToRare3",
    "regal-shard": "Metadata/Items/Currency/CurrencyUpgradeMagicToRareShard",
    "transmute": "Metadata/Items/Currency/CurrencyUpgradeToMagic",
    "greater-orb-of-transmutation": "Metadata/Items/Currency/CurrencyUpgradeToMagic2",
    "perfect-orb-of-transmutation": "Metadata/Items/Currency/CurrencyUpgradeToMagic3",
    "transmutation-shard": "Metadata/Items/Currency/CurrencyUpgradeToMagicShard",
    "aug": "Metadata/Items/Currency/CurrencyAddModToMagic",
    "greater-orb-of-augmentation": "Metadata/Items/Currency/CurrencyAddModToMagic2",
    "perfect-orb-of-augmentation": "Metadata/Items/Currency/CurrencyAddModToMagic3",
    "scrap": "Metadata/Items/Currency/CurrencyArmourQuality",
    "whetstone": "Metadata/Items/Currency/CurrencyWeaponQuality",
    "gcp": "Metadata/Items/Currency/CurrencyGemQuality",
    "bauble": "Metadata/Items/Currency/CurrencyFlaskQuality",
    "etcher": "Metadata/Items/Currency/CurrencyMagicQuality",
    "artificers": "Metadata/Items/Currency/CurrencyAddEquipmentSocket",
    "artificers-shard": "Metadata/Items/Currency/CurrencyAddEquipmentSocketShard",
    "wisdom": "Metadata/Items/Currency/CurrencyIdentification",
    "cryptic-key": "Metadata/Items/Currency/StrongboxKey",
    "vaal-cultivation-orb": "Metadata/Items/Currency/CurrencyIncursionMutateUnique",
    "crystallised-corruption": "Metadata/Items/Currency/CurrencyIncursionDoubleCorruptGem",
    "architects-orb": "Metadata/Items/Currency/CurrencyIncursionDoubleCorrupt",
    "orb-of-extraction": "Metadata/Items/Currency/CurrencyIncursionExtractAllSocketablesCurrency",
    "core-destabiliser": "Metadata/Items/Currency/CurrencyIncursionModifySoulCore",
    "vaal-blacksmiths-infuser": "Metadata/Items/Currency/CurrencyIncursionMartialWeaponQuality",
    "vaal-armourers-infuser": "Metadata/Items/Currency/CurrencyIncursionWeaponOrArmourQualityHigh",
    "vaal-catalysing-infuser": "Metadata/Items/Currency/CurrencyIncursionJewelleryQuality",
    "vaal-arcanists-infuser": "Metadata/Items/Currency/CurrencyIncursionCasterWeaponQuality",
    "vaal-siphoner": "Metadata/Items/Currency/CurrencyIncursionVaalIncubator",
    "ancient-infuser": "Metadata/Items/Currency/CurrencyIncursionCorruptTablet",
    "yaomacs-orb-of-sacrifice": "Metadata/Items/Currency/CurrencyIncursionMutateCorruptionEnchantWeapon",
    "kopecs-orb-of-sacrifice": "Metadata/Items/Currency/CurrencyIncursionMutateCorruptionEnchantArmour",
    "kamasas-orb-of-sacrifice": "Metadata/Items/Currency/CurrencyIncursionMutateCorruptionEnchantJewellery",
    "yuguls-orb-of-sacrifice": "Metadata/Items/Currency/CurrencyIncursionMutateCorruptionEnchantJewel",
}
GGG_TO_NINJA = {v: k for k, v in NINJA_TO_GGG.items()}


def fetch_json(url: str):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read()
        if resp.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        return json.loads(raw.decode("utf-8"))


def fetch_ggg_top_pairs(league_id: str, valid_ids: set):
    """Return dict: ninja_id -> list of up to 4 most-traded paired ninja_ids by actual traded volume."""
    now_hour = (int(time.time()) // 3600) * 3600
    markets = []
    # Try last 1h, 2h, 3h slots until we get populated markets
    for offset in (3600, 7200, 10800):
        try:
            d = fetch_json(GGG_EXCHANGE_URL.format(ts=now_hour - offset))
            m = [x for x in d.get("markets", []) if x.get("league") == league_id]
            if m:
                markets = m
                break
        except Exception:
            continue

    pair_vols = {cid: {} for cid in valid_ids}
    for m in markets:
        mp = m.get("market_pair") or []
        if len(mp) != 2:
            continue
        id_a = GGG_TO_NINJA.get(mp[0])
        id_b = GGG_TO_NINJA.get(mp[1])
        if not id_a or not id_b or id_a == id_b:
            continue
        if id_a not in valid_ids or id_b not in valid_ids:
            continue
        vt = m.get("volume_traded") or {}
        vol_a = float(vt.get(mp[0]) or 0)
        vol_b = float(vt.get(mp[1]) or 0)
        if vol_a > 0:
            pair_vols[id_a][id_b] = pair_vols[id_a].get(id_b, 0.0) + vol_a
        if vol_b > 0:
            pair_vols[id_b][id_a] = pair_vols[id_b].get(id_a, 0.0) + vol_b

    top_pairs = {}
    for cid, others in pair_vols.items():
        ranked = sorted(others.items(), key=lambda x: x[1], reverse=True)
        top_pairs[cid] = [oid for oid, _ in ranked[:4]]
    return top_pairs


def main():
    leagues = fetch_json(LEAGUES_URL)
    if not isinstance(leagues, list) or not leagues:
        raise RuntimeError("No leagues returned from poe.ninja")

    league_id = leagues[0].get("id") or leagues[0].get("name")
    url = OVERVIEW_URL.format(league=urllib.parse.quote(str(league_id)))
    data = fetch_json(url)

    items_map = {it["id"]: it for it in data.get("items", []) if "id" in it}
    valid_ids = {line["id"] for line in data.get("lines", []) if line.get("id")}

    try:
        top_pairs_map = fetch_ggg_top_pairs(league_id, valid_ids)
    except Exception as e:
        print("Warning: GGG exchange pair fetch failed, falling back:", e)
        top_pairs_map = {}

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
                "topPairs": top_pairs_map.get(cid, []),
                "change7d": round(float(spark.get("totalChange") or 0), 1),
            }
        )

    currencies.sort(key=lambda x: x["volume"], reverse=True)

    payload = {
        "league": league_id,
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "poe.ninja + GGG Currency Exchange",
        "core": data.get("core", {}),
        "currencies": currencies,
    }

    out_path = os.path.join(os.path.dirname(__file__), "..", "data", "prices.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Updated {out_path}: league={league_id}, count={len(currencies)}")
    for c in currencies[:12]:
        print(f"  {c['id']:24s} -> topPairs={c['topPairs']}")


if __name__ == "__main__":
    main()
