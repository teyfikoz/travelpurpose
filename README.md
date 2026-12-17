# TravelPurpose

**City travel purpose classification** — instantly know why people travel to a destination: BUSINESS, LEISURE, CULTURAL, MEDICAL, RELIGIOUS, VFR and more. Covers 426 destinations across Europe, Asia, the Americas, Africa and Oceania. Zero dependencies.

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
| `CULTURAL` | Heritage, museums, arts, historic sites | 363 |
| `LEISURE` | Tourism, vacation, recreation | 338 |
| `BUSINESS` | Commercial hub, corporate travel | 262 |
| `ADVENTURE` | Outdoor, trekking, diving, extreme sports | 164 |
| `SPORTS` | Sporting events and stadiums | 50 |
| `GASTRONOMY` | Food and wine destinations | 47 |
| `TRANSIT` | Air-hub transfers and stopovers | 40 |
| `VFR` | Visiting friends and relatives, diaspora | 33 |
| `MEDICAL` | Medical tourism, healthcare travel | 28 |
| `EDUCATION` | University cities, student travel | 21 |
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

## Data Source

The classification reflects **airline-industry destination taxonomy** — how the aviation sector categorizes cities by the dominant reason passengers fly there. This means some classifications differ from general tourist expectations:

- Istanbul's primary tag is `CULTURAL`, but it also carries `BUSINESS`, `TRANSIT` and `MEDICAL` (hair-transplant and medical-tourism traffic)
- Paris is primarily `LEISURE`, with `CULTURAL`, `BUSINESS`, `VFR` and `GASTRONOMY` alongside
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
