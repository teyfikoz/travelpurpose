# TravelPurpose

**City travel purpose classification** — instantly know why people travel to a destination, with evidence: BUSINESS, LEISURE, CULTURAL, MEDICAL, RELIGIOUS, VFR and more. Covers 426 destinations across Europe, Asia, the Americas, Africa and Oceania. Zero dependencies.

[![PyPI version](https://badge.fury.io/py/travelpurpose.svg)](https://pypi.org/project/travelpurpose/)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![GitHub Sponsors](https://img.shields.io/github/sponsors/teyfikoz?label=Sponsor&logo=GitHub)](https://github.com/sponsors/teyfikoz)

## Installation

```bash
pip install travelpurpose
```

## Quick Start

```python
from travelpurpose import TravelPurpose

tp = TravelPurpose()

# Classify a single city (case- and diacritic-insensitive: "İzmir" == "Izmir")
result = tp.classify("Antalya")
print(result.primary_tag)   # LEISURE
print(result.tags)          # ['LEISURE', 'ADVENTURE', 'CULTURAL']
print(result.country)       # Turkey
print(result.region)        # Europe
print(result.is_leisure())  # True

# A business-dominant city
biz = tp.classify("Frankfurt")
print(biz.primary_tag)      # BUSINESS
print(biz.is_business())    # True

# A religious destination
medina = tp.classify("Medina")
print(medina.primary_tag)    # RELIGIOUS
print(medina.is_religious()) # True

# Unknown cities return UNKNOWN (no exception, no fake tag)
unknown = tp.classify("Atlantis")
print(unknown.is_known)     # False
print(unknown.primary_tag)  # UNKNOWN
print(unknown.tags)         # []

# Search by tag (a city matches every tag it carries, not only its primary one)
leisure_cities = tp.search("LEISURE")
print(len(leisure_cities))  # 338

# Search by region
africa = tp.search_by_region("Africa")
print(len(africa))          # 50

# Dataset statistics
stats = tp.stats()
print(stats["total_cities"])        # 426
print(stats["tags"]["LEISURE"])     # 338
print(len(tp))                      # 426
```

> **Integration note:** `classify()` never raises for an unrecognized city. It returns
> `is_known=False`, `primary_tag == "UNKNOWN"` and an empty tag list, so unknown inputs
> never leak into a real segment. (Before 3.1.0 they were reported as `BUSINESS`.)

## Travel Purpose Tags

Each city carries **one or more** tags, ordered by relevance. The first is `primary_tag`.
Counts below are the number of cities carrying each tag (a city can be counted under several tags).

| Tag | Description | Cities |
|-----|-------------|-------|
| `CULTURAL` | Heritage, museums, arts, historic sites | 374 |
| `LEISURE` | Tourism, vacation, recreation | 338 |
| `BUSINESS` | Commercial hub, corporate travel | 280 |
| `ADVENTURE` | Outdoor, trekking, diving, extreme sports | 164 |
| `SPORTS` | Sporting events and stadiums | 98 |
| `EDUCATION` | University cities, student travel | 94 |
| `TRANSIT` | Air-hub transfers and stopovers | 66 |
| `GASTRONOMY` | Food and wine destinations | 47 |
| `VFR` | Visiting friends and relatives, diaspora | 33 |
| `MEDICAL` | Medical tourism, healthcare travel | 28 |
| `NATURE` | National parks, wildlife, landscapes | 17 |
| `RELIGIOUS` | Pilgrimage, holy sites | 14 |
| `NIGHTLIFE` | Clubs, bars, party destinations | 13 |

Cities also carry Level-2 `subcategories` (e.g. `FINANCE_HUB`, `BEACH_RESORT`, `PILGRIMAGE`)
and Level-3 `traveler_profiles` (e.g. `BLEISURE`, `EXPAT`, `STUDENT`). See `tp.stats()` for the full breakdown.

## Regional Coverage

- **Europe**: 141 cities
- **Asia**: 109 cities
- **Americas**: 102 cities
- **Africa**: 50 cities
- **Oceania**: 23 cities
- **Asia-Pacific**: 1 city

Middle East destinations (e.g. Medina, Dubai) are filed under **Asia**.
`search_by_region()` matches on substring, so `search_by_region("Asia")` returns 110 cities
(Asia plus the one Asia-Pacific entry).

## Visiting Friends & Relatives (VFR) signal

Diaspora ties between a traveler's country and a destination, from **UN DESA International
Migrant Stock 2024** (country-level counts only — no personal data is used or inferred).

```python
from travelpurpose import TravelPurpose

tp = TravelPurpose()
vfr = tp.vfr_signal("Germany", "Antalya")      # city or country as destination
print(vfr["destination_country"])              # Turkey
print(vfr["destination_born_in_origin"])       # 1504743
print(vfr["level"])                            # HIGH
print(tp.vfr_signal("France", "Paris")["level"])    # DOMESTIC
print(tp.vfr_signal("Narnia", "Paris")["level"])    # UNKNOWN
```

`destination_born_in_origin` = people born in the destination country living in the traveler's
country (they fly home to see family); `origin_born_in_destination` is the reverse.
`level`: HIGH ≥ 500k, MEDIUM ≥ 100k, LOW ≥ 20k, otherwise NONE (pairs under 20k are stored as 0).

## Evidence behind the tags

Since 3.2.0, tags are cross-checked against **Wikidata** (CC0): UNESCO sites, universities,
museums, airport passengers (latest reported year), stock exchanges, international-organisation
headquarters, 40k+ seat stadiums, convention centres and beaches located in each city.
Evidence only ever *adds* a tag (curated primary tags are never changed), and the counts are
available on every result:

```python
geneva = tp.classify("Geneva")
print(geneva.evidence["intl_org_hq"])               # 6
print(geneva.has_subcategory("DIPLOMATIC_HUB"))     # True
print("wikidata" in geneva.data_source)             # True
```

Rules and thresholds live in [`scripts/apply_evidence.py`](scripts/apply_evidence.py); the
collection is reproducible with `scripts/wikidata_resolve.py` and `scripts/wikidata_evidence.py`.

## Data Source

The classification reflects **airline-industry destination taxonomy** — how the aviation sector categorizes cities by the dominant reason passengers fly there. This means some classifications differ from general tourist expectations:

- Istanbul's primary tag is `CULTURAL`, but it also carries `BUSINESS`, `TRANSIT`, `MEDICAL` (hair-transplant and medical-tourism traffic) and `EDUCATION`
- Paris is primarily `LEISURE`, with `CULTURAL`, `BUSINESS`, `VFR`, `GASTRONOMY`, `EDUCATION` and `TRANSIT` alongside
- `BUSINESS` covers commercial hubs where corporate travel dominates (e.g. Frankfurt)

This makes the dataset well-suited for travel tech, booking analytics, and insurance segmentation where the **aviation-industry perspective** is relevant.

## Use Cases

- **Travel apps** — filter destinations by trip purpose
- **Insurance** — categorize policies by destination type
- **Booking analytics** — segment data by city purpose in airline/OTA context
- **Marketing** — target campaigns by travel motivation
- **GIS tools** — enrich geospatial datasets with travel context

## API Reference

### `TravelPurpose()`

<!-- readme-test: skip -->
```python
tp = TravelPurpose()

tp.classify(city: str) → CityResult
tp.search(tag: str) → List[CityResult]
tp.search_by_region(region: str) → List[CityResult]
tp.vfr_signal(origin_country: str, destination: str) → dict
tp.stats() → dict
tp.all_tags() → List[str]          # alias of all_categories()
tp.all_subcategories() → List[str]
tp.all_traveler_profiles() → List[str]
len(tp)  # number of cities in dataset
```

### `CityResult`

<!-- readme-test: skip -->
```python
result.city          # str
result.country       # str
result.region        # str
result.tags          # List[str]  — one or more tags, most relevant first (alias: categories)
result.primary_tag   # str — first tag (alias: primary_category)
result.subcategories      # List[str]
result.traveler_profiles  # List[str]
result.evidence      # dict — Wikidata counts behind derived tags ({} if none)
result.data_source   # str  — provenance of the tags
result.is_known      # bool — False for unrecognized cities (primary_tag is then "UNKNOWN", tags [])
result.is_business() → bool
result.is_leisure()  → bool
result.is_medical()  → bool
result.is_religious()→ bool
result.is_cultural() → bool
result.is_vfr()      → bool
result.to_dict()     → dict
```

## Support the Project

If TravelPurpose powers your app, consider [sponsoring on GitHub](https://github.com/sponsors/teyfikoz).

## License

MIT
