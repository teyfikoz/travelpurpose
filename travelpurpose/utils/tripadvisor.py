"""
TripAdvisor harvester for city tags.

Uses public attraction pages and structured data only.
No login, no private APIs.
"""

import logging

from travelpurpose.utils.harvest import BaseHarvester, safe_harvest

logger = logging.getLogger(__name__)


class TripAdvisorHarvester(BaseHarvester):
    """Harvester for TripAdvisor public data."""

    BASE_URL = "https://www.tripadvisor.com"

    # TripAdvisor attraction category → travelpurpose tag mapping
    CATEGORY_MAP = {
        "beaches": "LEISURE",
        "outdoor activities": "LEISURE",
        "nature & parks": "LEISURE",
        "amusement parks": "LEISURE",
        "water parks": "LEISURE",
        "spas": "LEISURE",
        "golf courses": "LEISURE",
        "ski & snowboard areas": "LEISURE",
        "conference centers": "BUSINESS",
        "convention centers": "BUSINESS",
        "business districts": "BUSINESS",
        "trade centers": "BUSINESS",
        "religious sites": "RELIGIOUS",
        "churches & cathedrals": "RELIGIOUS",
        "mosques": "RELIGIOUS",
        "synagogues": "RELIGIOUS",
        "temples & shrines": "RELIGIOUS",
        "pilgrimage sites": "RELIGIOUS",
        "medical facilities": "MEDICAL",
        "hospitals": "MEDICAL",
        "health & wellness": "MEDICAL",
        "thermal baths": "MEDICAL",
        "cruise terminals": "CRUISE",
        "ports": "CRUISE",
        "harbors & marinas": "CRUISE",
        "neighborhoods": "SECONDHOME",
        "residential areas": "SECONDHOME",
    }

    @safe_harvest
    def get_city_tags(self, city_name: str, country: str = "") -> list[dict]:
        """
        Get tags for a city from TripAdvisor public attraction pages.

        Args:
            city_name: City name
            country: Optional country name

        Returns:
            List of tag dictionaries
        """
        tags = []

        # TripAdvisor attractions search URL pattern
        search_query = city_name.replace(" ", "+")
        url = f"{self.BASE_URL}/Attractions-g0-Activities-{search_query}.html"

        page_tags = self.extract_tags_from_page(url, city_name, "tripadvisor")
        tags.extend(page_tags)

        # Map TripAdvisor categories to travelpurpose tags
        mapped = []
        for tag in tags:
            tag_lower = tag.get("tag", "").lower()
            for category, purpose_tag in self.CATEGORY_MAP.items():
                if category in tag_lower:
                    mapped.append({
                        "tag": purpose_tag,
                        "source": "tripadvisor",
                        "confidence": 0.75,
                        "raw": tag.get("tag", ""),
                    })
                    break

        # Fallback: keyword scan
        tripadvisor_keywords = [
            ("beach", "LEISURE"),
            ("resort", "LEISURE"),
            ("conference", "BUSINESS"),
            ("business", "BUSINESS"),
            ("mosque", "RELIGIOUS"),
            ("church", "RELIGIOUS"),
            ("temple", "RELIGIOUS"),
            ("hospital", "MEDICAL"),
            ("spa", "MEDICAL"),
            ("cruise", "CRUISE"),
            ("port", "CRUISE"),
        ]

        for tag in tags:
            tag_lower = tag.get("tag", "").lower()
            for keyword, purpose_tag in tripadvisor_keywords:
                if keyword in tag_lower:
                    mapped.append({
                        "tag": purpose_tag,
                        "source": "tripadvisor_kw",
                        "confidence": 0.60,
                        "raw": tag.get("tag", ""),
                    })
                    break

        logger.info(
            "TripAdvisor: %s → %d raw tags, %d mapped",
            city_name, len(tags), len(mapped)
        )
        return mapped if mapped else tags
