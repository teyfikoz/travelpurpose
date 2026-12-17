"""Collect hard, countable evidence per city from Wikidata (CC0).

Input : travelpurpose/data/evidence/qids.json
Output: travelpurpose/data/evidence/wikidata_evidence.json
        {city: {"unesco": n, "universities": n, "museums": n, "max_airport_pax": n,
                "stock_exchanges": n, "big_stadiums": n, "intl_org_hq": n,
                "beaches": n, "convention_centres": n}}
Located-in uses `P131` up to two hops, so items in a city's districts count.
"""
import json
import time
from pathlib import Path

import requests

EV = Path(__file__).resolve().parent.parent / "travelpurpose" / "data" / "evidence"
UA = {"User-Agent": "TravelPurpose-enrichment/3.2 (https://github.com/teyfikoz/travelpurpose)"}
LOC = "wdt:P131/wdt:P131?"

COUNT_QUERIES = {
    "unesco":            f"?x wdt:P1435 wd:Q9259 . ?x {LOC} ?city .",
    "universities":      f"?x wdt:P31/wdt:P279? wd:Q3918 . ?x {LOC} ?city .",
    "museums":           f"?x wdt:P31/wdt:P279? wd:Q33506 . ?x {LOC} ?city .",
    "stock_exchanges":   "?x wdt:P31 wd:Q11691 . ?x wdt:P131|wdt:P159 ?city .",
    "big_stadiums":      f"?x wdt:P31/wdt:P279? wd:Q483110 ; wdt:P1083 ?cap . FILTER(?cap >= 40000) ?x {LOC} ?city .",
    "intl_org_hq":       "?x wdt:P31/wdt:P279? wd:Q245065 ; wdt:P159 ?city .",
    "beaches":           f"?x wdt:P31 wd:Q40080 . ?x {LOC} ?city .",
    "convention_centres": f"?x wdt:P31/wdt:P279? wd:Q1137809 . ?x {LOC} ?city .",
}
PAX_QUERY = "?a wdt:P931 ?city ; wdt:P3872 ?v ."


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


def main() -> None:
    qids = {k: v["qid"] for k, v in json.loads((EV / "qids.json").read_text()).items() if v}
    by_qid = {}
    for name, q in qids.items():
        by_qid.setdefault(q, []).append(name)
    out = {name: {} for name in qids}
    qlist = list(by_qid)
    for feature, pattern in {**COUNT_QUERIES, "max_airport_pax": PAX_QUERY}.items():
        for i in range(0, len(qlist), 40):
            values = " ".join(f"wd:{q}" for q in qlist[i:i + 40])
            agg = "(MAX(?v) AS ?n)" if feature == "max_airport_pax" else "(COUNT(DISTINCT ?x) AS ?n)"
            rows = sparql(f"SELECT ?city {agg} WHERE {{ VALUES ?city {{ {values} }} {pattern} }} GROUP BY ?city")
            got = {r["city"]["value"].rsplit("/", 1)[1]: int(float(r["n"]["value"])) for r in rows}
            for q in qlist[i:i + 40]:
                for name in by_qid[q]:
                    out[name][feature] = got.get(q, 0)
            time.sleep(1)
        print(feature, "done", flush=True)
        (EV / "wikidata_evidence.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
