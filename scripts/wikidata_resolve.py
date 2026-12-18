"""Resolve every city in world_cities.json to a Wikidata QID (label/alias + country match).

Output: travelpurpose/data/evidence/qids.json  {city_name: {"qid":..., "label":..., "pop":...}}
Re-run safe: already-resolved cities are kept.
"""
import json
import time
import unicodedata
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent / "travelpurpose" / "data"
OUT = ROOT / "evidence" / "qids.json"
UA = {"User-Agent": "TravelPurpose-enrichment/3.2 (https://github.com/teyfikoz/travelpurpose)"}
SPARQL = "https://query.wikidata.org/sparql"
ALIAS_COUNTRY = {
    "united states": "united states of america", "usa": "united states of america",
    "china": "people's republic of china", "turkiye": "turkey", "czech republic": "czech republic",
    "south korea": "south korea", "russia": "russia", "uk": "united kingdom",
    "taiwan": "taiwan", "vietnam": "vietnam", "the netherlands": "kingdom of the netherlands",
    "netherlands": "kingdom of the netherlands", "ivory coast": "ivory coast", "republic of congo": "republic of the congo",
    "french polynesia": "france", "puerto rico": "united states of america",
}


# dataset names that are not plain city names → Wikidata search string
SEARCH_AS = {
    "Maldives Male": "Malé", "San Jose CR": "San José", "Seychelles Victoria": "Victoria, Seychelles",
    "Kuala Lumpur Medical": "Kuala Lumpur", "Budapest Medical": "Budapest",
}


# verified by hand (wbgetentities label + P17 country) where search picks the wrong entity
PINNED = {
    "Krakow": "Q31487", "Poznan": "Q268", "Lodz": "Q580", "Taipei Medical": "Q1867",
    "Seoul Medical": "Q8684", "Portland Oregon": "Q6106",
    # search returned the state/province/village of the same name
    "Salzburg": "Q34713",
    "Chiang Mai": "Q52028",
    "Yogyakarta": "Q7568",
    "Lima": "Q2868",
    "Sao Paulo": "Q174",
    "Rio de Janeiro": "Q8678",
    "Dakar": "Q3718",
    "Khartoum": "Q1963",
    "Nur-Sultan": "Q1520",
    "Bariloche": "Q47772",
    "Lombok": "Q7564",
    "Langkawi": "Q273303",
    "New York": "Q60",
}


def n(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().strip()


def country_ok(want: str, got: str) -> bool:
    ws = {n(want), ALIAS_COUNTRY.get(n(want), n(want))}
    gs = {n(got), ALIAS_COUNTRY.get(n(got), n(got))}
    if {"hong kong", "macau"} & ws:
        ws.add("people's republic of china")
    return any(w == g or w in g or g in w for w in ws for g in gs)


def query(q: str) -> list[dict]:
    for attempt in range(4):
        r = requests.get(SPARQL, params={"query": q, "format": "json"}, headers=UA, timeout=90)
        if r.status_code == 200:
            return r.json()["results"]["bindings"]
        time.sleep(5 * (attempt + 1))
    r.raise_for_status()
    return []


def search_candidates(name: str) -> list[str]:
    r = requests.get("https://www.wikidata.org/w/api.php", headers=UA, timeout=30, params={
        "action": "wbsearchentities", "search": name, "language": "en", "type": "item",
        "limit": 10, "format": "json"})
    return [x["id"] for x in r.json().get("search", [])]


def main() -> None:
    cities = json.loads((ROOT / "world_cities.json").read_text())
    OUT.parent.mkdir(exist_ok=True)
    done = json.loads(OUT.read_text()) if OUT.exists() else {}
    for name, qid in PINNED.items():
        done[name] = {"qid": qid, "label": name, "pop": 0, "pinned": True}
    for i, c in enumerate(cities):
        if done.get(c["name"]):
            continue
        qids = search_candidates(SEARCH_AS.get(c["name"], c["name"]))
        if not qids:
            done[c["name"]] = None
            continue
        values = " ".join(f"wd:{q}" for q in qids)
        rows = query(f"""SELECT ?item ?itemLabel ?countryLabel (MAX(?p) AS ?pop) WHERE {{
          VALUES ?item {{ {values} }}
          ?item wdt:P17 ?country . OPTIONAL {{ ?item wdt:P1082 ?p }}
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
        }} GROUP BY ?item ?itemLabel ?countryLabel""")
        best = None
        for row in rows:
            if not country_ok(c["country"], row["countryLabel"]["value"]) or "diocese" in row["itemLabel"]["value"].lower():
                continue
            pop = float(row.get("pop", {}).get("value", 0) or 0)
            rank = qids.index(row["item"]["value"].rsplit("/", 1)[1])
            exact = n(row["itemLabel"]["value"]) == n(SEARCH_AS.get(c["name"], c["name"]))
            # prefer exact label, then populated places (largest), then search rank
            score = (exact, pop > 0, -rank if pop == 0 else pop)
            if best is None or score > best[0]:
                best = (score, {"qid": row["item"]["value"].rsplit("/", 1)[1],
                                "label": row["itemLabel"]["value"], "pop": int(pop)})
        done[c["name"]] = best[1] if best else None
        if i % 25 == 0:
            OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1))
            print(i, c["name"], done[c["name"]], flush=True)
        time.sleep(0.3)
    OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1))
    print("resolved", sum(1 for v in done.values() if v), "/", len(cities))


if __name__ == "__main__":
    main()
