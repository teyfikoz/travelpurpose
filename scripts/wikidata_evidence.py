"""Collect hard, countable evidence per city from Wikidata (CC0).

Input : travelpurpose/data/evidence/qids.json
Output: travelpurpose/data/evidence/wikidata_evidence.json
        {city: {"unesco": n, "universities": n, "museums": n, "max_airport_pax": n,
                "stock_exchanges": n, "big_stadiums": n, "intl_org_hq": n,
                "beaches": n, "convention_centres": n}}
Located-in uses `P131` up to two hops, so items in a city's districts count.
"""
import datetime
import json
import sys
import time
from pathlib import Path

import requests

EV = Path(__file__).resolve().parent.parent / "travelpurpose" / "data" / "evidence"
UA = {"User-Agent": "TravelPurpose-enrichment/3.2 (https://github.com/teyfikoz/travelpurpose)"}
LOC = "wdt:P131/wdt:P131?"

COUNT_QUERIES = {
    "unesco":            f"?x wdt:P1435 wd:Q9259 . ?x {LOC} ?city .",
    "universities":      f"?x wdt:P31/wdt:P279? wd:Q3918 . ?x {LOC} ?city .",
    # explicit museum types: the subclass path times out for large cities
    "museums":           f"VALUES ?t {{ wd:Q33506 wd:Q207694 wd:Q16735822 wd:Q588140 wd:Q17431399 }} "
                         f"?x wdt:P31 ?t . ?x {LOC} ?city .",
    "stock_exchanges":   "?x wdt:P31 wd:Q11691 . ?x wdt:P131|wdt:P159 ?city .",
    "big_stadiums":      f"?x wdt:P31/wdt:P279? wd:Q483110 ; wdt:P1083 ?cap . FILTER(?cap >= 40000) ?x {LOC} ?city .",
    "intl_org_hq":       "?x wdt:P31/wdt:P279? wd:Q245065 ; wdt:P159 ?city .",
    "beaches":           f"?x wdt:P31 wd:Q40080 . ?x {LOC} ?city .",
    "convention_centres": f"?x wdt:P31/wdt:P279? wd:Q1137809 . ?x {LOC} ?city .",
}
BATCH = {"museums": 8}
PAX_QUERY = None  # handled by airport_pax(): latest dated value per airport, max over airports


def sparql(q: str) -> list[dict]:
    for attempt in range(5):
        try:
            r = requests.post("https://query.wikidata.org/sparql", data={"query": q, "format": "json"},
                              headers=UA, timeout=120)
            if r.status_code == 200:
                return r.json()["results"]["bindings"]
        except requests.RequestException:
            pass
        time.sleep(10 * (attempt + 1))
    raise RuntimeError("SPARQL failed:\n" + q[:300])


def airport_pax(city_qids: list[str]) -> dict[str, int]:
    """Annual passengers (P3872) of airports serving each city: the latest dated value per
    airport (MAX would pick planned-capacity figures, e.g. 185M for Riyadh), max over airports."""
    values = " ".join(f"wd:{q}" for q in city_qids)
    rows = sparql(f"SELECT ?city ?a ?v ?t WHERE {{ VALUES ?city {{ {values} }} "
                  f"?a wdt:P931 ?city ; p:P3872 ?st . ?st ps:P3872 ?v . OPTIONAL {{ ?st pq:P585 ?t }} }}")
    latest: dict[tuple[str, str], tuple[str, int]] = {}
    for r in rows:
        key = (r["city"]["value"].rsplit("/", 1)[1], r["a"]["value"])
        t = r.get("t", {}).get("value", "")
        if not t or t[:4] > str(datetime.date.today().year):
            continue  # undated or future-dated figures are capacity targets, not traffic
        v = int(float(r["v"]["value"]))
        if v > 125_000_000:
            continue  # above the busiest airport on record (~108M): a capacity figure entered as traffic
        if key not in latest or t > latest[key][0]:
            latest[key] = (t, v)
    out: dict[str, int] = {}
    for (city, _), (_, v) in latest.items():
        out[city] = max(out.get(city, 0), v)
    return out


def main() -> None:
    qids = {k: v["qid"] for k, v in json.loads((EV / "qids.json").read_text()).items() if v}
    by_qid = {}
    for name, q in qids.items():
        by_qid.setdefault(q, []).append(name)
    target = EV / "wikidata_evidence.json"
    out = json.loads(target.read_text()) if target.exists() else {}
    for name in qids:
        out.setdefault(name, {})
    qlist = list(by_qid)
    wanted = set(sys.argv[1:])  # optional: only these features (lets runs go in parallel)
    for feature, pattern in {**COUNT_QUERIES, "max_airport_pax": PAX_QUERY}.items():
        if feature == "max_airport_pax" and (not wanted or feature in wanted):
            for i in range(0, len(qlist), 40):
                got = airport_pax(qlist[i:i + 40])
                for q in qlist[i:i + 40]:
                    for name in by_qid[q]:
                        out[name][feature] = got.get(q, 0)
                time.sleep(1)
            print(feature, "done", flush=True)
            if wanted:
                (EV / f"_part_{feature}.json").write_text(json.dumps({k: v[feature] for k, v in out.items()}))
            continue
        if (wanted and feature not in wanted) or (not wanted and all(feature in v for v in out.values())):
            continue
        part = EV / f"_part_{feature}.json"
        if wanted:
            out = {name: {} for name in qids}
        step = BATCH.get(feature, 40)
        for i in range(0, len(qlist), step):
            values = " ".join(f"wd:{q}" for q in qlist[i:i + step])
            agg = "(MAX(?v) AS ?n)" if feature == "max_airport_pax" else "(COUNT(DISTINCT ?x) AS ?n)"
            rows = sparql(f"SELECT ?city {agg} WHERE {{ VALUES ?city {{ {values} }} {pattern} }} GROUP BY ?city")
            got = {r["city"]["value"].rsplit("/", 1)[1]: int(float(r["n"]["value"])) for r in rows}
            for q in qlist[i:i + step]:
                for name in by_qid[q]:
                    out[name][feature] = got.get(q, 0)
            time.sleep(1)
        print(feature, "done", flush=True)
        if wanted:
            part.write_text(json.dumps({k: v[feature] for k, v in out.items()}))
        else:
            target.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True))


def merge() -> None:
    """Fold _part_<feature>.json files from parallel runs into wikidata_evidence.json."""
    target = EV / "wikidata_evidence.json"
    out = json.loads(target.read_text()) if target.exists() else {}
    for part in sorted(EV.glob("_part_*.json")):
        feature = part.stem.removeprefix("_part_")
        for name, value in json.loads(part.read_text()).items():
            out.setdefault(name, {})[feature] = value
        part.unlink()
    target.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True))


if __name__ == "__main__":
    merge() if sys.argv[1:] == ["--merge"] else main()
