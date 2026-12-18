"""Turn Wikidata counts into tags. Only ADDS tags/subcategories that the evidence supports;
never removes curated ones. Each city gets an `_evidence` block (raw counts + QID) so every
derived tag is auditable.

Rules (counts are items located in the city per Wikidata, CC0):
  unesco >= 1                         → CULTURAL + UNESCO_SITE
  universities >= 20                  → EDUCATION + UNIVERSITY_CITY
  museums >= 25                       → CULTURAL + MUSEUMS
  airport pax (latest year) >= 40M    → TRANSIT + MEGA_AIR_HUB
  stock_exchanges >= 1 and pax >= 10M → BUSINESS + FINANCE_HUB
  intl_org_hq >= 2                    → BUSINESS + DIPLOMATIC_HUB
  big_stadiums (>=40k seats) >= 2     → SPORTS + SPORTS_STADIUM
  convention_centres >= 3             → BUSINESS + MICE
  beaches >= 5 and population < 3M    → LEISURE + BEACH_RESORT  (megacities with beaches are not resorts)
"""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "travelpurpose" / "data"

RULES = [
    (lambda e: e.get("unesco", 0) >= 1, "CULTURAL", "UNESCO_SITE"),
    (lambda e: e.get("universities", 0) >= 20, "EDUCATION", "UNIVERSITY_CITY"),
    (lambda e: e.get("museums", 0) >= 25, "CULTURAL", "MUSEUMS"),
    (lambda e: e.get("max_airport_pax", 0) >= 40_000_000, "TRANSIT", "MEGA_AIR_HUB"),
    (lambda e: e.get("stock_exchanges", 0) >= 1 and e.get("max_airport_pax", 0) >= 10_000_000,
     "BUSINESS", "FINANCE_HUB"),
    (lambda e: e.get("intl_org_hq", 0) >= 2, "BUSINESS", "DIPLOMATIC_HUB"),
    (lambda e: e.get("big_stadiums", 0) >= 2, "SPORTS", "SPORTS_STADIUM"),
    (lambda e: e.get("convention_centres", 0) >= 3, "BUSINESS", "MICE"),
    (lambda e: e.get("beaches", 0) >= 5 and 0 < e.get("population", 0) < 3_000_000, "LEISURE", "BEACH_RESORT"),
]


def main() -> None:
    cities = json.loads((DATA / "world_cities.json").read_text())
    ev = json.loads((DATA / "evidence" / "wikidata_evidence.json").read_text())
    qids = json.loads((DATA / "evidence" / "qids.json").read_text())
    added_tags = added_subs = touched = 0
    for c in cities:
        e = ev.get(c["name"])
        if not e:
            continue
        e = {**e, "population": qids[c["name"]].get("pop", 0)}
        before = (list(c["tags"]), list(c.get("subcategories", [])))
        subs = c.setdefault("subcategories", [])
        reasons = []
        for rule, tag, sub in RULES:
            if rule(e):
                if tag not in c["tags"]:
                    c["tags"].append(tag)   # appended: curated primary tag stays first
                    added_tags += 1
                    reasons.append(tag)
                if sub not in subs:
                    subs.append(sub)
                    added_subs += 1
        c["_evidence"] = {"wikidata_qid": qids[c["name"]]["qid"], **e}
        if (c["tags"], subs) != before:
            touched += 1
            src = c.get("_data_source", "")
            if "wikidata" not in src:
                c["_data_source"] = (src + " + " if src else "") + "wikidata/evidence"
        if not subs:
            del c["subcategories"]
    (DATA / "world_cities.json").write_text(json.dumps(cities, ensure_ascii=False, indent=2))
    print(f"cities changed={touched} tags added={added_tags} subcategories added={added_subs}")


if __name__ == "__main__":
    main()
