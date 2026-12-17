"""Visiting-friends-and-relatives (VFR) signal from country-level diaspora data.

Uses UN DESA International Migrant Stock 2024: the number of people born in
country A who live in country B. Only aggregate, country-level counts are used;
no personal data is processed.
"""
from __future__ import annotations

import json
import unicodedata
from functools import lru_cache
from pathlib import Path

_ALIASES = {
    "bolivia": "bolivia (plurinational state of)", "bosnia": "bosnia and herzegovina",
    "czech republic": "czechia", "hong kong": "china, hong kong sar", "iran": "iran (islamic republic of)",
    "ivory coast": "cote d'ivoire", "laos": "lao people's democratic republic",
    "macau": "china, macao sar", "macao": "china, macao sar", "moldova": "republic of moldova",
    "republic of congo": "congo", "russia": "russian federation", "south korea": "republic of korea",
    "korea": "republic of korea", "taiwan": "china, taiwan province of china",
    "tanzania": "united republic of tanzania", "turkey": "turkiye", "united states": "united states of america",
    "usa": "united states of america", "us": "united states of america", "uk": "united kingdom",
    "venezuela": "venezuela (bolivarian republic of)", "vietnam": "viet nam", "syria": "syrian arab republic",
    "palestine": "state of palestine", "cape verde": "cabo verde", "the netherlands": "netherlands",
}

LEVELS = ((500_000, "HIGH"), (100_000, "MEDIUM"), (20_000, "LOW"))


def _n(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower().strip()


@lru_cache(maxsize=1)
def _data() -> tuple[dict, dict[str, str]]:
    raw = json.loads((Path(__file__).parent / "data" / "diaspora_un_desa_2024.json").read_text("utf-8"))
    code_by_name = {_n(name): code for code, name in raw["names"].items()}
    return raw, code_by_name


def country_code(country: str) -> str | None:
    """UN M49 code for a country name (English, common aliases accepted)."""
    raw, code_by_name = _data()
    key = _n(country)
    return code_by_name.get(_ALIASES.get(key, key))


def _level(stock: int) -> str:
    for threshold, name in LEVELS:
        if stock >= threshold:
            return name
    return "NONE"


def vfr_signal(origin_country: str, destination_country: str) -> dict:
    """How strong are diaspora ties between a traveler's country and a destination country.

    `destination_born_in_origin`: people born in the destination country living in the origin
    country (they fly "home" to visit family). `origin_born_in_destination`: the reverse
    (friends and relatives fly out to visit them). `level` reflects the larger of the two.
    """
    raw, _ = _data()
    o, d = country_code(origin_country), country_code(destination_country)
    result = {"origin_country": origin_country, "destination_country": destination_country,
              "destination_born_in_origin": None, "origin_born_in_destination": None,
              "level": "UNKNOWN", "source": raw["source"]}
    if o is None or d is None:
        return result
    if o == d:
        result["level"] = "DOMESTIC"
        return result
    a = raw["pairs"].get(f"{d}>{o}", 0)
    b = raw["pairs"].get(f"{o}>{d}", 0)
    result.update(destination_born_in_origin=a, origin_born_in_destination=b, level=_level(max(a, b)))
    return result
