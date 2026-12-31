#!/usr/bin/env python3
"""Fetch ALL 15 PoE2 Exchange categories (poe.ninja), official Korean names (Exiled-Exchange-2), and GGG Exchange market stats."""

import gzip
import json
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

USER_AGENT = "poe2-currency-calculator-github-pages/2.1"
LEAGUES_URL = "https://poe.ninja/poe2/api/economy/leagues"
OVERVIEW_URL = "https://poe.ninja/poe2/api/economy/exchange/current/overview?league={league}&type={cat}"
GGG_EXCHANGE_URL = "https://web.poecdn.com/api/currency-exchange/poe2/{ts}"
EE2_KO_URL = "https://raw.githubusercontent.com/Kvan7/Exiled-Exchange-2/master/renderer/public/data/ko/items.ndjson"

EXCHANGE_CATEGORIES = [
    ("Currency", "화폐"),
    ("Ritual", "징조"),
    ("LineageSupportGems", "혈통 젬"),
    ("Abyss", "심연"),
    ("Fragments", "조각"),
    ("Essences", "에센스"),
    ("SoulCores", "영혼 핵"),
    ("Runes", "룬"),
    ("Delirium", "환영"),
    ("Breach", "균열"),
    ("Expedition", "탐험"),
    ("Idols", "우상"),
    ("UncutGems", "미가공 젬"),
    ("Verisium", "베리시움"),
    ("Forgemarks", "인장"),
]

EXTRA_KO_OVERRIDES = {
    "Sevira's First Signet": "세비라의 첫 번째 인장",
    "Sevira's Second Signet": "세비라의 두 번째 인장",
    "Sevira's Devotion": "세비라의 헌신",
    "Sevira's Malice": "세비라의 악의",
    "Silas' Hunger": "실라스의 굶주림",
    "Hyrri's Draw": "하이리의 당기기",
    "Lundara's Gale": "룬다라의 강풍",
    "Meginord's Pride": "메기노르드의 자부심",
    "Greatwolf's Bane": "위대한 늑대의 파멸",
    "Solerai's Spite": "솔레라이의 앙심",
    "Viridi's Lead": "비리디의 솔선",
}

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


def fetch_raw(url: str):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "*/*",
            "Accept-Encoding": "gzip",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read()
        if resp.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        return raw.decode("utf-8")


def fetch_json(url: str):
    return json.loads(fetch_raw(url))


def fetch_korean_names_and_icons():
    ko_map = dict(EXTRA_KO_OVERRIDES)
    icon_map = {}
    try:
        text = fetch_raw(EE2_KO_URL)
        for line in text.splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            ref = obj.get("refName")
            ko = obj.get("name")
            ico = obj.get("icon")
            if ref and ko:
                ko_map[ref] = ko
            if ref and ico and ico.startswith("https://web.poecdn.com/"):
                icon_map.setdefault(ref, ico)
    except Exception as e:
        print("Warning: failed to fetch EE2 ko names/icons:", e)
    return ko_map, icon_map


def fetch_ggg_market_stats(league_id: str, valid_ids: set):
    now_hour = (int(time.time()) // 3600) * 3600
    markets = []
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
    traded_markets = {cid: 0 for cid in valid_ids}
    unit_volume = {cid: 0 for cid in valid_ids}

    for m in markets:
        mp = m.get("market_pair") or []
        if len(mp) != 2:
            continue
        vt = m.get("volume_traded") or {}
        for p in mp:
            nid = GGG_TO_NINJA.get(p)
            if nid and nid in valid_ids:
                v = int(vt.get(p) or 0)
                if v > 0:
                    traded_markets[nid] += 1
                    unit_volume[nid] += v

        id_a = GGG_TO_NINJA.get(mp[0])
        id_b = GGG_TO_NINJA.get(mp[1])
        if id_a and id_b and id_a != id_b and id_a in valid_ids and id_b in valid_ids:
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

    return top_pairs, traded_markets, unit_volume


def main():
    leagues = fetch_json(LEAGUES_URL)
    if not isinstance(leagues, list) or not leagues:
        raise RuntimeError("No leagues returned from poe.ninja")

    ko_map, icon_map = fetch_korean_names_and_icons()
    league_id = leagues[0].get("id") or leagues[0].get("name")
    all_items = []
    seen_ids = set()
    core_data = {}

    for cat_key, cat_ko in EXCHANGE_CATEGORIES:
        url = OVERVIEW_URL.format(
            league=urllib.parse.quote(str(league_id)),
            cat=urllib.parse.quote(cat_key),
        )
        try:
            data = fetch_json(url)
        except Exception as e:
            print(f"Warning: failed category {cat_key}: {e}")
            continue

        if cat_key == "Currency":
            core_data = data.get("core", {})

        items_map = {it["id"]: it for it in data.get("items", []) if "id" in it}
        for line in data.get("lines", []):
            cid = line.get("id")
            if not cid or cid in seen_ids:
                continue
            val = line.get("primaryValue") or 0
            if not val or val <= 0:
                continue
            seen_ids.add(cid)
            it = items_map.get(cid, {})
            en_name = it.get("name", cid)
            spark = line.get("sparkline") or {}
            all_items.append(
                {
                    "id": cid,
                    "name": en_name,
                    "ko": ko_map.get(en_name, en_name),
                    "tab": cat_key,
                    "image": icon_map.get(en_name) or it.get("image", ""),
                    "divineValue": round(float(val), 8),
                    "volume": round(float(line.get("volumePrimaryValue") or 0), 2),
                    "tradedMarkets": 0,
                    "unitVolume": 0,
                    "maxVolumeCurrency": line.get("maxVolumeCurrency", ""),
                    "topPairs": [],
                    "change7d": round(float(spark.get("totalChange") or 0), 1),
                }
            )

    currency_ids = {x["id"] for x in all_items if x["tab"] == "Currency"}
    try:
        top_pairs_map, traded_markets_map, unit_volume_map = fetch_ggg_market_stats(league_id, currency_ids)
        for item in all_items:
            if item["id"] in currency_ids:
                item["tradedMarkets"] = traded_markets_map.get(item["id"], 0)
                item["unitVolume"] = unit_volume_map.get(item["id"], 0)
                item["topPairs"] = top_pairs_map.get(item["id"], [])
    except Exception as e:
        print("Warning: GGG exchange stats fetch failed:", e)

    all_items.sort(key=lambda x: (x["tradedMarkets"], x["volume"]), reverse=True)

    payload = {
        "league": league_id,
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "poe.ninja + GGG Currency Exchange",
        "core": core_data,
        "currencies": all_items,
    }

    out_path = os.path.join(os.path.dirname(__file__), "..", "data", "prices.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

    print(f"Updated {out_path}: league={league_id}, total={len(all_items)}")


if __name__ == "__main__":
    main()
