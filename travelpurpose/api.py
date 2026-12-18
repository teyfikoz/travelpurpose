"""
TravelPurpose OOP API — hierarchical city classification with subcategories
and traveler profiles.

Taxonomy (3 levels):
  Level 1 — main category  : BUSINESS, LEISURE, CULTURAL, TRANSIT, MEDICAL,
                              ADVENTURE, SPORTS, RELIGIOUS, EDUCATION,
                              VFR, NIGHTLIFE, GASTRONOMY, NATURE
  Level 2 — subcategory    : MICE, FINANCE_HUB, BEACH_RESORT, UNESCO_SITE,
                              MEGA_AIR_HUB, MEDICAL_TOURISM, WELLNESS_SPA,
                              TREKKING, DIVING, SKIING, PILGRIMAGE,
                              UNIVERSITY_CITY, DIASPORA_HUB, PARTY_DESTINATION,
                              CASINO, FOOD_CAPITAL, WINE_REGION, NATIONAL_PARK,
                              WILDLIFE, ECO_TOURISM, … (see SUBCATEGORY_TAXONOMY)
  Level 3 — traveler profile: VFR, STUDENT, EXPAT, BACKPACKER, LUXURY,
                               BLEISURE, CRUISE, SOLO, GROUP

Usage:
    from travelpurpose import TravelPurpose

    tp = TravelPurpose()
    r  = tp.classify("Frankfurt")
    print(r.primary_category)        # "BUSINESS"
    print(r.categories)              # ["BUSINESS", "TRANSIT", "VFR", "CULTURAL"]
    print(r.subcategories)           # ["FINANCE_HUB", "MEGA_AIR_HUB", "DIASPORA_HUB"]
    print(r.traveler_profiles)       # ["VFR", "BLEISURE", "EXPAT"]
    print(r.to_dict())
"""

from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

_DATA_DIR = Path(__file__).parent / "data"
_WORLD_CITIES_PATH = _DATA_DIR / "world_cities.json"

# ── Taxonomy ──────────────────────────────────────────────────────────────────

# Level-1 main categories
MAIN_CATEGORIES: list[str] = [
    "BUSINESS",
    "LEISURE",
    "CULTURAL",
    "TRANSIT",
    "MEDICAL",
    "ADVENTURE",
    "SPORTS",
    "RELIGIOUS",
    "EDUCATION",
    "VFR",           # Visiting Friends & Relatives / diaspora
    "NIGHTLIFE",
    "GASTRONOMY",
    "NATURE",
]

# Level-2 subcategories grouped under their parent
SUBCATEGORY_TAXONOMY: dict[str, list[str]] = {
    "BUSINESS": [
        "MICE",             # Meetings, Incentives, Conferences, Exhibitions
        "FINANCE_HUB",
        "TECH_HUB",
        "TRADE_CENTER",
        "DIPLOMATIC_HUB",
        "STARTUP_HUB",
    ],
    "LEISURE": [
        "BEACH_RESORT",
        "ISLAND",
        "ALL_INCLUSIVE",
        "ROMANTIC",
        "LUXURY_RESORT",
        "SPA_WELLNESS",
        "CITY_BREAK",
        "SHOPPING_DESTINATION",
    ],
    "CULTURAL": [
        "UNESCO_SITE",
        "MUSEUMS",
        "ARCHITECTURE",
        "OLD_TOWN",
        "PERFORMING_ARTS",
        "HISTORICAL_RUINS",
        "ART_GALLERIES",
        "FILM_LOCATION",
    ],
    "TRANSIT": [
        "MEGA_AIR_HUB",
        "STOPOVER_CITY",
        "PORT_OF_CALL",
        "RAIL_HUB",
    ],
    "MEDICAL": [
        "MEDICAL_TOURISM",
        "DENTAL_TOURISM",
        "FERTILITY_CLINIC",
        "HAIR_TRANSPLANT",
        "CARDIAC_SURGERY",
        "ONCOLOGY_CENTER",
        "THERMAL_SPA",
    ],
    "ADVENTURE": [
        "TREKKING",
        "DIVING",
        "CLIMBING",
        "EXTREME_SPORTS",
        "SAFARI",
        "BACKPACKING",
        "DESERT_EXPEDITION",
        "JUNGLE_TREK",
    ],
    "SPORTS": [
        "SKIING",
        "GOLF",
        "FOOTBALL_TOURISM",
        "F1_CIRCUIT",
        "CYCLING",
        "SURFING",
        "SAILING",
        "MARATHON_DESTINATION",
        "SPORTS_STADIUM",       # 2+ stadiums with 40k+ seats (Wikidata)
    ],
    "RELIGIOUS": [
        "PILGRIMAGE",
        "SPIRITUAL_RETREAT",
        "TEMPLE_CIRCUIT",
        "CHURCH_ROUTE",
        "MOSQUE_CIRCUIT",
        "JEWISH_HERITAGE",
    ],
    "EDUCATION": [
        "UNIVERSITY_CITY",
        "LANGUAGE_SCHOOL",
        "RESEARCH_CENTER",
        "STUDENT_EXCHANGE",
    ],
    "VFR": [
        "DIASPORA_HUB",          # large immigrant/expat community
        "EXPAT_COMMUNITY",
        "RETIREMENT_EXPAT",
        "WORK_MIGRATION",
    ],
    "NIGHTLIFE": [
        "PARTY_DESTINATION",
        "CASINO",
        "MUSIC_SCENE",
        "BAR_DISTRICT",
        "CLUB_SCENE",
    ],
    "GASTRONOMY": [
        "FOOD_CAPITAL",
        "WINE_REGION",
        "STREET_FOOD",
        "MICHELIN_DINING",
        "LOCAL_CUISINE",
    ],
    "NATURE": [
        "NATIONAL_PARK",
        "WILDLIFE",
        "ECO_TOURISM",
        "VOLCANIC_LANDSCAPE",
        "GLACIER",
        "RAINFOREST",
        "MARINE_RESERVE",
    ],
}

# Level-3 traveler profiles
TRAVELER_PROFILES: list[str] = [
    "VFR",        # Visiting Friends & Relatives
    "STUDENT",
    "EXPAT",
    "BACKPACKER",
    "LUXURY",
    "BLEISURE",   # Business + Leisure
    "CRUISE",
    "SOLO",
    "GROUP_TOUR",
    "PILGRIMAGE",
    "MEDICAL_TRAVELER",
    "DIGITAL_NOMAD",
]

# ── Internal mapping helpers ──────────────────────────────────────────────────

# Legacy main_category strings → canonical MAIN_CATEGORIES tag
_CATEGORY_TO_TAG: dict[str, str] = {
    # original cities.json / cities_enhanced.json values
    "Business":               "BUSINESS",
    "Leisure":                "LEISURE",
    "Culture_Heritage":       "CULTURAL",
    "Transit_Gateway":        "TRANSIT",
    "Medical_Health":         "MEDICAL",
    "Medical_Tourism":        "MEDICAL",
    "Beach_Resort":           "LEISURE",        # subcategory elevated
    "Nightlife_Entertainment":"NIGHTLIFE",
    "Adventure":              "ADVENTURE",
    "Sports":                 "SPORTS",
    "Religious":              "RELIGIOUS",
    "Education":              "EDUCATION",
    "VFR":                    "VFR",
    "Gastronomy":             "GASTRONOMY",
    "Nature":                 "NATURE",
    # finer-grained tags from Booking.com enrichment → nearest Level-1 category
    "ARTS":                   "CULTURAL",
    "HISTORICAL":             "CULTURAL",
    "DESIGN":                 "CULTURAL",
    "ECO":                    "NATURE",
    "ROMANTIC":               "LEISURE",
    "LUXURY":                 "LEISURE",
    "BLEISURE":               "BUSINESS",
    # already-uppercase passthrough
    **{c: c for c in MAIN_CATEGORIES},
}

# Legacy subcategory strings → canonical SUBCATEGORY_TAXONOMY values
_SUBCAT_MAP: dict[str, str] = {
    "UNESCO_Site":             "UNESCO_SITE",
    "UNESCO":                  "UNESCO_SITE",
    "Museums":                 "MUSEUMS",
    "Architecture":            "ARCHITECTURE",
    "Finance_Hub":             "FINANCE_HUB",
    "Tech_Hub":                "TECH_HUB",
    "Shopping":                "SHOPPING_DESTINATION",
    "Gastronomy":              "FOOD_CAPITAL",
    "Gastronomy_Hub":          "FOOD_CAPITAL",
    "Luxury":                  "LUXURY_RESORT",
    "Romantic":                "ROMANTIC",
    "Beachfront":              "BEACH_RESORT",
    "Beach":                   "BEACH_RESORT",
    "Island":                  "ISLAND",
    "All_Inclusive":           "ALL_INCLUSIVE",
    "Old_Town":                "OLD_TOWN",
    "Relics":                  "HISTORICAL_RUINS",
    "Performing_Arts":         "PERFORMING_ARTS",
    "Wellness_Spa":            "SPA_WELLNESS",
    "Spa":                     "SPA_WELLNESS",
    "Casinos":                 "CASINO",
    "Casino":                  "CASINO",
    "Nightlife_Entertainment": "PARTY_DESTINATION",
    "Party_District":          "PARTY_DESTINATION",
    "Diving_Spots":            "DIVING",
    "Diving":                  "DIVING",
    "City_Break":              "CITY_BREAK",
    "Mega_Air_Hub":            "MEGA_AIR_HUB",
    "Diplomatic_Hub":          "DIPLOMATIC_HUB",
    "MICE":                    "MICE",
    "Diaspora_Hub":            "DIASPORA_HUB",
    "University_City":         "UNIVERSITY_CITY",
    "Student_City":            "UNIVERSITY_CITY",
    "Wine_Region":             "WINE_REGION",
    "Food_Capital":            "FOOD_CAPITAL",
    "National_Park":           "NATIONAL_PARK",
    "Wildlife":                "WILDLIFE",
    "Safari":                  "SAFARI",
    "Trekking":                "TREKKING",
    "Skiing":                  "SKIING",
    "Golf":                    "GOLF",
    "Football_Tourism":        "FOOTBALL_TOURISM",
    "Pilgrimage":              "PILGRIMAGE",
    "Spiritual_Retreat":       "SPIRITUAL_RETREAT",
    "Medical_Tourism":         "MEDICAL_TOURISM",
    "Dental_Tourism":          "DENTAL_TOURISM",
    "Hair_Transplant":         "HAIR_TRANSPLANT",
    "Thermal_Spa":             "THERMAL_SPA",
    "Startup_Hub":             "STARTUP_HUB",
    "Film_Location":           "FILM_LOCATION",
    "Eco_Tourism":             "ECO_TOURISM",
    "Marine_Reserve":          "MARINE_RESERVE",
    "F1_Circuit":              "F1_CIRCUIT",
    "Port_Of_Call":            "PORT_OF_CALL",
    "Backpacking":             "BACKPACKING",
    # wikidata raw tags
    "airport":                 "MEGA_AIR_HUB",
    "architecture":            "ARCHITECTURE",
    "beach":                   "BEACH_RESORT",
    "business":                "FINANCE_HUB",
    "casino":                  "CASINO",
    "city_break":              "CITY_BREAK",
    "diving":                  "DIVING",
    "finance":                 "FINANCE_HUB",
    "gastronomy":              "FOOD_CAPITAL",
    "island":                  "ISLAND",
    "luxury":                  "LUXURY_RESORT",
    "museum":                  "MUSEUMS",
    "nightlife":               "PARTY_DESTINATION",
    "old_town":                "OLD_TOWN",
    "relics":                  "HISTORICAL_RUINS",
    "resort":                  "LUXURY_RESORT",
    "romantic":                "ROMANTIC",
    "shopping":                "SHOPPING_DESTINATION",
    "spa":                     "SPA_WELLNESS",
    "tech":                    "TECH_HUB",
    "unesco":                  "UNESCO_SITE",
}

_DEFAULT_CATEGORY = "BUSINESS"
UNKNOWN_CATEGORY = "UNKNOWN"   # returned for cities not in the dataset


def _normalise(text: str) -> str:
    """Lowercase + strip diacritics so Zürich == Zurich, Medellín == Medellin."""
    stripped = unicodedata.normalize("NFKD", text.strip()).encode("ascii", "ignore").decode("ascii")
    return stripped.lower()


# ── CityResult ────────────────────────────────────────────────────────────────

@dataclass
class CityResult:
    """
    Full classification result for one city.

    Attributes:
        city             : canonical city name
        country          : country name
        region           : continent/macro-region
        categories       : ordered list of Level-1 categories (first = primary)
        subcategories    : Level-2 detail tags (unordered)
        traveler_profiles: Level-3 traveler types (VFR, STUDENT, EXPAT, …)
        is_known         : False when city not found in dataset
    """

    city: str
    country: str
    region: str
    categories: list[str]
    subcategories: list[str] = field(default_factory=list)
    traveler_profiles: list[str] = field(default_factory=list)
    is_known: bool = True
    _raw: dict = field(default_factory=dict, repr=False)

    # ── backward-compat properties ────────────────────────────────────────────

    @property
    def tags(self) -> list[str]:
        """Alias for categories (backward compatibility)."""
        return self.categories

    @property
    def primary_tag(self) -> str:
        """Alias for primary_category (backward compatibility)."""
        return self.primary_category

    @property
    def primary_category(self) -> str:
        if not self.is_known:
            return UNKNOWN_CATEGORY
        return self.categories[0] if self.categories else _DEFAULT_CATEGORY

    # ── boolean helpers ───────────────────────────────────────────────────────

    def is_business(self) -> bool:
        return "BUSINESS" in self.categories

    def is_leisure(self) -> bool:
        return "LEISURE" in self.categories

    def is_cultural(self) -> bool:
        return "CULTURAL" in self.categories

    def is_medical(self) -> bool:
        return "MEDICAL" in self.categories

    def is_vfr(self) -> bool:
        return "VFR" in self.categories or "VFR" in self.traveler_profiles

    def is_student_city(self) -> bool:
        return "EDUCATION" in self.categories or "STUDENT" in self.traveler_profiles

    def is_religious(self) -> bool:
        return "RELIGIOUS" in self.categories

    @property
    def evidence(self) -> dict:
        """Raw Wikidata counts behind evidence-derived tags (empty if none).

        Keys: wikidata_qid, unesco, universities, museums, max_airport_pax,
        stock_exchanges, big_stadiums, intl_org_hq, beaches, convention_centres.
        """
        return dict(self._raw.get("_evidence", {}))

    @property
    def data_source(self) -> str:
        """Where this city's tags come from ("" = curated without a recorded source)."""
        return self._raw.get("_data_source", "")

    def has_subcategory(self, sub: str) -> bool:
        return sub.upper() in self.subcategories

    # ── serialization ─────────────────────────────────────────────────────────

    def to_dict(self) -> dict:
        return {
            "city": self.city,
            "country": self.country,
            "region": self.region,
            "primary_category": self.primary_category,
            "primary_tag": self.primary_category,          # backward compat
            "categories": self.categories,
            "tags": self.categories,                       # backward compat
            "subcategories": self.subcategories,
            "traveler_profiles": self.traveler_profiles,
            "is_known": self.is_known,
            "data_source": self.data_source,
            "evidence": self.evidence,
        }

    def __repr__(self) -> str:
        sub_str = f", subs={self.subcategories[:3]}" if self.subcategories else ""
        prof_str = f", profiles={self.traveler_profiles}" if self.traveler_profiles else ""
        return (
            f"CityResult(city={self.city!r}, "
            f"primary={self.primary_category!r}, "
            f"categories={self.categories}"
            f"{sub_str}{prof_str})"
        )


def _build_unknown(city_name: str) -> CityResult:
    return CityResult(
        city=city_name,
        country="Unknown",
        region="Unknown",
        categories=[],
        is_known=False,
    )


# ── Row parsing ───────────────────────────────────────────────────────────────

def _parse_categories(row: dict) -> list[str]:
    """Extract Level-1 categories from a city row (any format)."""
    raw = row.get("tags") or row.get("main_categories") or row.get("categories") or []
    if isinstance(raw, str):
        raw = [raw]

    # cities_enhanced: tags is a list of dicts  → use main_categories instead
    if raw and isinstance(raw[0], dict):
        raw = row.get("main_categories") or []

    result: list[str] = []
    for item in raw:
        if not isinstance(item, str):
            continue
        mapped = _CATEGORY_TO_TAG.get(item)
        if mapped and mapped not in result:
            result.append(mapped)

    if not result:
        result.append(_DEFAULT_CATEGORY)
    return result


def _parse_subcategories(row: dict) -> list[str]:
    """Extract Level-2 subcategories from a city row."""
    result: list[str] = []

    # From explicit 'subcategories' list
    for item in row.get("subcategories", []):
        if isinstance(item, str):
            mapped = _SUBCAT_MAP.get(item, item.upper())
            if mapped not in result:
                result.append(mapped)

    # From wikidata 'tags' list (list of dicts with 'tag' key)
    for item in row.get("tags", []):
        if isinstance(item, dict):
            raw_tag = item.get("tag", "")
            mapped = _SUBCAT_MAP.get(raw_tag)
            if mapped and mapped not in result:
                result.append(mapped)

    return result


def _parse_traveler_profiles(row: dict) -> list[str]:
    """Extract Level-3 traveler profiles from a city row."""
    result: list[str] = []
    for item in row.get("traveler_profiles", []):
        if isinstance(item, str) and item.upper() in TRAVELER_PROFILES:
            p = item.upper()
            if p not in result:
                result.append(p)
    return result


def _row_to_city_result(row: dict) -> CityResult:
    return CityResult(
        city=row["name"],
        country=row.get("country", ""),
        region=row.get("region", ""),
        categories=_parse_categories(row),
        subcategories=_parse_subcategories(row),
        traveler_profiles=_parse_traveler_profiles(row),
        is_known=True,
        _raw=row,
    )


# ── TravelPurpose ─────────────────────────────────────────────────────────────

class TravelPurpose:
    """
    Hierarchical travel purpose classifier.

    Three-level taxonomy:
      Level 1  categories       — BUSINESS, LEISURE, CULTURAL, VFR, …
      Level 2  subcategories    — MICE, FINANCE_HUB, BEACH_RESORT, DIASPORA_HUB, …
      Level 3  traveler_profiles— VFR, STUDENT, EXPAT, BLEISURE, …

    Example:
        >>> tp = TravelPurpose()
        >>> r = tp.classify("Frankfurt")
        >>> r.primary_category
        'BUSINESS'
        >>> r.subcategories
        ['FINANCE_HUB', 'MICE', 'MEGA_AIR_HUB', 'DIASPORA_HUB']
        >>> r.traveler_profiles
        ['VFR', 'BLEISURE', 'EXPAT']
        >>> r.is_vfr()
        True
    """

    def __init__(self) -> None:
        self._cities: list[dict] = self._load()
        self._index: dict[str, dict] = {
            _normalise(row["name"]): row for row in self._cities
        }

    # ── data loading ──────────────────────────────────────────────────────────

    @staticmethod
    def _load() -> list[dict]:
        rows: list[dict] = []
        seen: set[str] = set()

        # 1. world_cities.json (primary)
        if _WORLD_CITIES_PATH.exists():
            with open(_WORLD_CITIES_PATH, encoding="utf-8") as f:
                rows = json.load(f)
            seen = {_normalise(r["name"]) for r in rows}

        # 2. cities_enhanced.json (merge new cities only)
        enhanced_path = _DATA_DIR / "cities_enhanced.json"
        if enhanced_path.exists():
            with open(enhanced_path, encoding="utf-8") as f:
                enhanced = json.load(f)
            for row in enhanced:
                key = _normalise(row["name"])
                if key not in seen:
                    if "region" not in row:
                        row["region"] = _infer_region(row.get("country", ""))
                    rows.append(row)
                    seen.add(key)

        return rows

    # ── classify ──────────────────────────────────────────────────────────────

    def classify(self, city_name: str) -> CityResult:
        """Classify a city by travel purpose (case-insensitive)."""
        row = self._index.get(_normalise(city_name))
        if row is None:
            return _build_unknown(city_name)
        return _row_to_city_result(row)

    # ── search by category ────────────────────────────────────────────────────

    def search(self, category: str) -> list[CityResult]:
        """Find cities matching a Level-1 category (e.g. 'VFR', 'MEDICAL')."""
        cat = category.upper()
        return [
            _row_to_city_result(row)
            for row in self._cities
            if cat in _parse_categories(row)
        ]

    def search_by_subcategory(self, subcategory: str) -> list[CityResult]:
        """Find cities matching a Level-2 subcategory (e.g. 'DIASPORA_HUB', 'SKIING')."""
        sub = subcategory.upper()
        # normalise through map first
        sub = _SUBCAT_MAP.get(sub, sub)
        return [
            _row_to_city_result(row)
            for row in self._cities
            if sub in _parse_subcategories(row)
        ]

    def search_by_traveler_profile(self, profile: str) -> list[CityResult]:
        """Find cities that explicitly target a traveler profile (e.g. 'VFR', 'STUDENT')."""
        prof = profile.upper()
        return [
            _row_to_city_result(row)
            for row in self._cities
            if prof in _parse_traveler_profiles(row)
        ]

    def search_by_region(self, region: str) -> list[CityResult]:
        """Find all cities in a region."""
        region_lower = region.lower()
        return [
            _row_to_city_result(row)
            for row in self._cities
            if region_lower in row.get("region", "").lower()
        ]

    # ── taxonomy introspection ────────────────────────────────────────────────

    def all_categories(self) -> list[str]:
        """Return all Level-1 categories defined in the taxonomy."""
        return list(MAIN_CATEGORIES)

    def all_subcategories(self, category: str | None = None) -> list[str]:
        """Return Level-2 subcategories, optionally filtered by parent category."""
        if category:
            return list(SUBCATEGORY_TAXONOMY.get(category.upper(), []))
        return [sub for subs in SUBCATEGORY_TAXONOMY.values() for sub in subs]

    def all_traveler_profiles(self) -> list[str]:
        """Return all Level-3 traveler profiles."""
        return list(TRAVELER_PROFILES)

    def all_tags(self) -> list[str]:
        """Alias for all_categories() — backward compatibility."""
        return self.all_categories()

    # ── VFR / diaspora ────────────────────────────────────────────────────────

    def vfr_signal(self, origin_country: str, destination: str) -> dict:
        """Diaspora ties between a traveler's country and a destination city or country.

        Based on UN DESA International Migrant Stock 2024 (country-level aggregates only).
        A city is resolved to its country; anything else is treated as a country name.
        Returns a dict with ``level`` in HIGH / MEDIUM / LOW / NONE / DOMESTIC / UNKNOWN.
        """
        from travelpurpose.diaspora import vfr_signal

        city = self.classify(destination)
        country = city.country if city.is_known else destination
        result = vfr_signal(origin_country, country)
        result["destination_city"] = city.city if city.is_known else None
        return result

    # ── stats ─────────────────────────────────────────────────────────────────

    def stats(self) -> dict:
        """Dataset summary: totals by category, subcategory, region, traveler profile."""
        cats: dict[str, int] = {}
        subs: dict[str, int] = {}
        regions: dict[str, int] = {}
        profiles: dict[str, int] = {}

        for row in self._cities:
            for c in _parse_categories(row):
                cats[c] = cats.get(c, 0) + 1
            for s in _parse_subcategories(row):
                subs[s] = subs.get(s, 0) + 1
            reg = row.get("region", "Unknown")
            regions[reg] = regions.get(reg, 0) + 1
            for p in _parse_traveler_profiles(row):
                profiles[p] = profiles.get(p, 0) + 1

        return {
            "total_cities": len(self._cities),
            "categories": dict(sorted(cats.items(), key=lambda x: -x[1])),
            "subcategories": dict(sorted(subs.items(), key=lambda x: -x[1])),
            "traveler_profiles": dict(sorted(profiles.items(), key=lambda x: -x[1])),
            "regions": regions,
            # backward compat
            "tags": dict(sorted(cats.items(), key=lambda x: -x[1])),
        }

    # ── dunder ────────────────────────────────────────────────────────────────

    def __len__(self) -> int:
        return len(self._cities)

    def __repr__(self) -> str:
        return f"TravelPurpose({len(self._cities)} cities)"


# ── Region inference ──────────────────────────────────────────────────────────

_REGION_MAP: dict[str, str] = {
    "Albania": "Europe", "Andorra": "Europe", "Austria": "Europe",
    "Belarus": "Europe", "Belgium": "Europe", "Bosnia": "Europe",
    "Bulgaria": "Europe", "Croatia": "Europe", "Cyprus": "Europe",
    "Czech Republic": "Europe", "Denmark": "Europe", "Estonia": "Europe",
    "Finland": "Europe", "France": "Europe", "Germany": "Europe",
    "Greece": "Europe", "Hungary": "Europe", "Iceland": "Europe",
    "Ireland": "Europe", "Italy": "Europe", "Kosovo": "Europe",
    "Latvia": "Europe", "Liechtenstein": "Europe", "Lithuania": "Europe",
    "Luxembourg": "Europe", "Malta": "Europe", "Moldova": "Europe",
    "Monaco": "Europe", "Montenegro": "Europe", "Netherlands": "Europe",
    "North Macedonia": "Europe", "Norway": "Europe", "Poland": "Europe",
    "Portugal": "Europe", "Romania": "Europe", "Russia": "Europe",
    "San Marino": "Europe", "Serbia": "Europe", "Slovakia": "Europe",
    "Slovenia": "Europe", "Spain": "Europe", "Sweden": "Europe",
    "Switzerland": "Europe", "Turkey": "Europe", "Ukraine": "Europe",
    "United Kingdom": "Europe",
    "Afghanistan": "Asia", "Armenia": "Asia", "Azerbaijan": "Asia",
    "Bahrain": "Asia", "Bangladesh": "Asia", "Bhutan": "Asia",
    "Brunei": "Asia", "Cambodia": "Asia", "China": "Asia",
    "Georgia": "Asia", "Hong Kong": "Asia", "India": "Asia",
    "Indonesia": "Asia", "Iran": "Asia", "Iraq": "Asia",
    "Israel": "Asia", "Japan": "Asia", "Jordan": "Asia",
    "Kazakhstan": "Asia", "Kuwait": "Asia", "Kyrgyzstan": "Asia",
    "Laos": "Asia", "Lebanon": "Asia", "Macau": "Asia",
    "Malaysia": "Asia", "Maldives": "Asia", "Mongolia": "Asia",
    "Myanmar": "Asia", "Nepal": "Asia", "North Korea": "Asia",
    "Oman": "Asia", "Pakistan": "Asia", "Palestine": "Asia",
    "Philippines": "Asia", "Qatar": "Asia", "Saudi Arabia": "Asia",
    "Singapore": "Asia", "South Korea": "Asia", "Sri Lanka": "Asia",
    "Syria": "Asia", "Taiwan": "Asia", "Tajikistan": "Asia",
    "Thailand": "Asia", "Timor-Leste": "Asia", "Turkmenistan": "Asia",
    "UAE": "Asia", "United Arab Emirates": "Asia", "Uzbekistan": "Asia",
    "Vietnam": "Asia", "Yemen": "Asia",
    "Argentina": "Americas", "Barbados": "Americas", "Bolivia": "Americas",
    "Brazil": "Americas", "Canada": "Americas", "Chile": "Americas",
    "Colombia": "Americas", "Costa Rica": "Americas", "Cuba": "Americas",
    "Dominican Republic": "Americas", "Ecuador": "Americas",
    "El Salvador": "Americas", "Guatemala": "Americas", "Haiti": "Americas",
    "Honduras": "Americas", "Jamaica": "Americas", "Mexico": "Americas",
    "Nicaragua": "Americas", "Panama": "Americas", "Paraguay": "Americas",
    "Peru": "Americas", "Puerto Rico": "Americas",
    "Trinidad and Tobago": "Americas", "United States": "Americas",
    "Uruguay": "Americas", "Venezuela": "Americas",
    "Algeria": "Africa", "Angola": "Africa", "Benin": "Africa",
    "Botswana": "Africa", "Cameroon": "Africa", "Cape Verde": "Africa",
    "Democratic Republic of the Congo": "Africa", "Egypt": "Africa",
    "Ethiopia": "Africa", "Ghana": "Africa", "Ivory Coast": "Africa",
    "Kenya": "Africa", "Libya": "Africa", "Madagascar": "Africa",
    "Malawi": "Africa", "Mali": "Africa", "Mauritius": "Africa",
    "Morocco": "Africa", "Mozambique": "Africa", "Namibia": "Africa",
    "Nigeria": "Africa", "Rwanda": "Africa", "Senegal": "Africa",
    "Sierra Leone": "Africa", "South Africa": "Africa", "Sudan": "Africa",
    "Tanzania": "Africa", "Tunisia": "Africa", "Uganda": "Africa",
    "Zambia": "Africa", "Zimbabwe": "Africa",
    "Republic of Congo": "Africa", "Djibouti": "Africa",
    "Gabon": "Africa", "Guinea": "Africa", "Burkina Faso": "Africa",
    "Togo": "Africa",
    "Australia": "Oceania", "Fiji": "Oceania", "New Zealand": "Oceania",
    "Papua New Guinea": "Oceania", "Samoa": "Oceania", "Tonga": "Oceania",
    "Vanuatu": "Oceania", "French Polynesia": "Oceania",
    "Seychelles": "Oceania",
}


def _infer_region(country: str) -> str:
    return _REGION_MAP.get(country, "Other")
