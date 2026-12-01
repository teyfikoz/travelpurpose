"""
TravelPurpose OOP API — high-level interface for city travel classification.

Usage:
    from travelpurpose import TravelPurpose

    tp = TravelPurpose()
    result = tp.classify("Istanbul")
    print(result.primary_tag)   # e.g. "CULTURAL"
    print(result.tags)          # e.g. ["CULTURAL", "BUSINESS", "TRANSIT"]
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

_DATA_DIR = Path(__file__).parent / "data"
_WORLD_CITIES_PATH = _DATA_DIR / "world_cities.json"

# Tag aliases: internal main_categories → uppercase tag
_CATEGORY_TO_TAG: dict[str, str] = {
    "Business": "BUSINESS",
    "Leisure": "LEISURE",
    "Culture_Heritage": "CULTURAL",
    "Transit_Gateway": "TRANSIT",
    "Medical_Tourism": "MEDICAL",
    "Adventure": "ADVENTURE",
    "Sports": "SPORTS",
    "Religious": "RELIGIOUS",
    "Education": "EDUCATION",
    # Already-uppercase passthrough
    "BUSINESS": "BUSINESS",
    "LEISURE": "LEISURE",
    "CULTURAL": "CULTURAL",
    "TRANSIT": "TRANSIT",
    "MEDICAL": "MEDICAL",
    "ADVENTURE": "ADVENTURE",
    "SPORTS": "SPORTS",
    "RELIGIOUS": "RELIGIOUS",
    "EDUCATION": "EDUCATION",
}

_DEFAULT_TAG = "BUSINESS"


def _normalise(text: str) -> str:
    return text.strip().lower()


@dataclass
class CityResult:
    """Classification result for a single city."""

    city: str
    country: str
    region: str
    tags: list[str]
    is_known: bool = True
    _raw: dict = field(default_factory=dict, repr=False)

    @property
    def primary_tag(self) -> str:
        return self.tags[0] if self.tags else _DEFAULT_TAG

    def is_business(self) -> bool:
        return "BUSINESS" in self.tags

    def is_leisure(self) -> bool:
        return "LEISURE" in self.tags

    def is_cultural(self) -> bool:
        return "CULTURAL" in self.tags

    def is_medical(self) -> bool:
        return "MEDICAL" in self.tags

    def to_dict(self) -> dict:
        return {
            "city": self.city,
            "country": self.country,
            "region": self.region,
            "tags": self.tags,
            "primary_tag": self.primary_tag,
            "is_known": self.is_known,
        }

    def __repr__(self) -> str:
        return f"CityResult(city={self.city!r}, primary_tag={self.primary_tag!r}, tags={self.tags})"


def _build_unknown(city_name: str) -> CityResult:
    return CityResult(
        city=city_name,
        country="Unknown",
        region="Unknown",
        tags=[_DEFAULT_TAG],
        is_known=False,
    )


def _row_to_tags(row: dict) -> list[str]:
    """Convert a city row's purposes/categories to uppercase tags.

    Handles three formats:
    1. world_cities.json: tags = ["BUSINESS", "LEISURE", ...]
    2. cities_enhanced.json: tags = [{"tag": "unesco", ...}], main_categories = [...]
    3. Legacy: main_categories as list of category strings
    """
    raw_tags = row.get("tags") or []
    if isinstance(raw_tags, str):
        raw_tags = [raw_tags]

    # If tags are dicts (enhanced format), fall back to main_categories
    if raw_tags and isinstance(raw_tags[0], dict):
        raw_tags = row.get("main_categories") or []

    if not raw_tags:
        raw_tags = row.get("main_categories") or []
    if isinstance(raw_tags, str):
        raw_tags = [raw_tags]

    result: list[str] = []
    for item in raw_tags:
        if not isinstance(item, str):
            continue
        mapped = _CATEGORY_TO_TAG.get(item)
        if mapped and mapped not in result:
            result.append(mapped)
    if not result:
        result.append(_DEFAULT_TAG)
    return result


class TravelPurpose:
    """
    High-level interface for travel purpose classification.

    Example:
        >>> tp = TravelPurpose()
        >>> r = tp.classify("Istanbul")
        >>> r.primary_tag
        'CULTURAL'
        >>> r.tags
        ['CULTURAL', 'BUSINESS', 'TRANSIT']
    """

    def __init__(self) -> None:
        self._cities: list[dict] = self._load()
        # Build lookup: normalised name → row
        self._index: dict[str, dict] = {
            _normalise(row["name"]): row for row in self._cities
        }

    # ── data loading ──────────────────────────────────────────────────────────

    @staticmethod
    def _load() -> list[dict]:
        """Load world cities dataset, merge with enhanced data if available."""
        rows: list[dict] = []

        # 1. Load comprehensive world cities dataset
        if _WORLD_CITIES_PATH.exists():
            with open(_WORLD_CITIES_PATH, encoding="utf-8") as f:
                rows = json.load(f)

        # 2. Merge enhanced / existing dataset (may add more cities or override)
        enhanced_path = _DATA_DIR / "cities_enhanced.json"
        if enhanced_path.exists():
            with open(enhanced_path, encoding="utf-8") as f:
                enhanced = json.load(f)
            existing_names = {_normalise(r["name"]) for r in rows}
            for row in enhanced:
                name_key = _normalise(row["name"])
                if name_key not in existing_names:
                    # Add region if missing
                    if "region" not in row:
                        row["region"] = _infer_region(row.get("country", ""))
                    # Normalise tags field
                    if "main_categories" in row and "tags" not in row:
                        row["tags"] = [
                            _CATEGORY_TO_TAG.get(c, c)
                            for c in (row["main_categories"] or [])
                        ]
                    rows.append(row)
                    existing_names.add(name_key)

        return rows

    # ── public API ────────────────────────────────────────────────────────────

    def classify(self, city_name: str) -> CityResult:
        """
        Classify a city's travel purpose.

        Args:
            city_name: Name of the city (case-insensitive)

        Returns:
            CityResult with tags, country, region, etc.
        """
        key = _normalise(city_name)
        row = self._index.get(key)
        if row is None:
            return _build_unknown(city_name)
        return CityResult(
            city=row["name"],
            country=row.get("country", ""),
            region=row.get("region", ""),
            tags=_row_to_tags(row),
            is_known=True,
            _raw=row,
        )

    def search(self, tag: str) -> list[CityResult]:
        """
        Find all cities with a given travel purpose tag.

        Args:
            tag: Tag to search for (e.g. "LEISURE", "BUSINESS", "MEDICAL")

        Returns:
            List of CityResult objects
        """
        tag_upper = tag.upper()
        results = []
        for row in self._cities:
            city_tags = _row_to_tags(row)
            if tag_upper in city_tags:
                results.append(
                    CityResult(
                        city=row["name"],
                        country=row.get("country", ""),
                        region=row.get("region", ""),
                        tags=city_tags,
                        is_known=True,
                        _raw=row,
                    )
                )
        return results

    def search_by_region(self, region: str) -> list[CityResult]:
        """
        Find all cities in a region.

        Args:
            region: Region name (e.g. "Europe", "Asia", "Americas")

        Returns:
            List of CityResult objects
        """
        region_lower = region.lower()
        results = []
        for row in self._cities:
            if region_lower in row.get("region", "").lower():
                results.append(
                    CityResult(
                        city=row["name"],
                        country=row.get("country", ""),
                        region=row.get("region", ""),
                        tags=_row_to_tags(row),
                        is_known=True,
                        _raw=row,
                    )
                )
        return results

    def stats(self) -> dict:
        """Return summary statistics for the dataset."""
        tag_counts: dict[str, int] = {}
        region_counts: dict[str, int] = {}
        for row in self._cities:
            for t in _row_to_tags(row):
                tag_counts[t] = tag_counts.get(t, 0) + 1
            reg = row.get("region", "Unknown")
            region_counts[reg] = region_counts.get(reg, 0) + 1
        return {
            "total_cities": len(self._cities),
            "tags": tag_counts,
            "regions": region_counts,
        }

    def all_tags(self) -> list[str]:
        """Return all unique tags present in the dataset."""
        seen: set[str] = set()
        result: list[str] = []
        for row in self._cities:
            for t in _row_to_tags(row):
                if t not in seen:
                    seen.add(t)
                    result.append(t)
        return result

    # ── dunder methods ────────────────────────────────────────────────────────

    def __len__(self) -> int:
        return len(self._cities)

    def __repr__(self) -> str:
        return f"TravelPurpose({len(self._cities)} cities)"


# ── helpers ───────────────────────────────────────────────────────────────────

_REGION_MAP: dict[str, str] = {
    # Europe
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
    # Asia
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
    # Americas
    "Argentina": "Americas", "Barbados": "Americas", "Bolivia": "Americas",
    "Brazil": "Americas", "Canada": "Americas", "Chile": "Americas",
    "Colombia": "Americas", "Costa Rica": "Americas", "Cuba": "Americas",
    "Dominican Republic": "Americas", "Ecuador": "Americas", "El Salvador": "Americas",
    "Guatemala": "Americas", "Haiti": "Americas", "Honduras": "Americas",
    "Jamaica": "Americas", "Mexico": "Americas", "Nicaragua": "Americas",
    "Panama": "Americas", "Paraguay": "Americas", "Peru": "Americas",
    "Puerto Rico": "Americas", "Trinidad and Tobago": "Americas",
    "United States": "Americas", "Uruguay": "Americas", "Venezuela": "Americas",
    # Africa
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
    # Oceania
    "Australia": "Oceania", "Fiji": "Oceania", "New Zealand": "Oceania",
    "Papua New Guinea": "Oceania", "Samoa": "Oceania", "Tonga": "Oceania",
    "Vanuatu": "Oceania",
    # Middle East (subset of Asia but sometimes separate)
    "Bahrain": "Asia", "Egypt": "Africa", "Iran": "Asia",
    "Iraq": "Asia", "Jordan": "Asia", "Kuwait": "Asia",
    "Lebanon": "Asia", "Oman": "Asia", "Qatar": "Asia",
    "Saudi Arabia": "Asia", "Syria": "Asia", "United Arab Emirates": "Asia",
    "Yemen": "Asia",
}


def _infer_region(country: str) -> str:
    return _REGION_MAP.get(country, "Other")
