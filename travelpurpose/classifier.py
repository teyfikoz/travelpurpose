"""
Core classifier — loads city data and exposes query methods.
No external dependencies.
"""
import json
from pathlib import Path
from typing import Dict, List, Optional

from .models import CityResult

_DATA_PATH = Path(__file__).parent / "data" / "cities.json"
_TAG_PRIORITY = ["MEDICAL", "RELIGIOUS", "CRUISE", "SECONDHOME", "LEISURE", "BUSINESS", "SEAMAN"]


def _load() -> List[dict]:
    with open(_DATA_PATH, encoding="utf-8") as f:
        return json.load(f)["cities"]


class TravelPurpose:
    """City travel purpose classifier backed by a curated destination dataset."""

    def __init__(self):
        raw = _load()
        self._data: Dict[str, dict] = {}
        for entry in raw:
            key = entry["city"].strip().lower()
            self._data[key] = entry
        self._total = len(raw)

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def classify(self, city: str) -> CityResult:
        """
        Classify a city by travel purpose.

        Returns a CityResult with `is_known=False` if the city is not in
        the dataset — in that case tags default to ['BUSINESS'] (most common).
        """
        entry = self._data.get(city.strip().lower())
        if entry is None:
            return CityResult(
                city=city,
                country="Unknown",
                region="Unknown",
                tags=["BUSINESS"],
                primary_tag="BUSINESS",
                is_known=False,
            )
        tags = entry["tags"]
        primary = next((t for t in _TAG_PRIORITY if t in tags), tags[0])
        return CityResult(
            city=entry["city"],
            country=entry["country"],
            region=entry["region"],
            tags=tags,
            primary_tag=primary,
            is_known=True,
        )

    def search(self, tag: str) -> List[CityResult]:
        """Return all cities matching a given tag (case-insensitive)."""
        tag_upper = tag.strip().upper()
        results = []
        for entry in self._data.values():
            if tag_upper in entry["tags"]:
                primary = next((t for t in _TAG_PRIORITY if t in entry["tags"]), entry["tags"][0])
                results.append(CityResult(
                    city=entry["city"],
                    country=entry["country"],
                    region=entry["region"],
                    tags=entry["tags"],
                    primary_tag=primary,
                ))
        return sorted(results, key=lambda r: r.city)

    def search_by_region(self, region: str) -> List[CityResult]:
        """Return all cities in a region (case-insensitive partial match)."""
        region_lower = region.strip().lower()
        results = []
        for entry in self._data.values():
            if region_lower in entry["region"].lower():
                primary = next((t for t in _TAG_PRIORITY if t in entry["tags"]), entry["tags"][0])
                results.append(CityResult(
                    city=entry["city"],
                    country=entry["country"],
                    region=entry["region"],
                    tags=entry["tags"],
                    primary_tag=primary,
                ))
        return sorted(results, key=lambda r: r.city)

    def stats(self) -> dict:
        """Return dataset statistics."""
        from collections import Counter
        tag_counts: Counter = Counter()
        region_counts: Counter = Counter()
        for entry in self._data.values():
            for t in entry["tags"]:
                tag_counts[t] += 1
            region_counts[entry["region"]] += 1
        return {
            "total_cities": self._total,
            "tags": dict(tag_counts.most_common()),
            "regions": dict(region_counts.most_common()),
        }

    def all_tags(self) -> List[str]:
        """Return all available tag names."""
        tags = set()
        for entry in self._data.values():
            tags.update(entry["tags"])
        return sorted(tags)

    def __len__(self) -> int:
        return self._total

    def __repr__(self) -> str:
        return f"TravelPurpose(cities={self._total})"
