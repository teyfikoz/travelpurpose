"""
Expedia harvester for city tags.

Uses public hotel/property listings and destination pages only.
No login, no private APIs.
"""

import logging

from travelpurpose.utils.harvest import BaseHarvester, safe_harvest

logger = logging.getLogger(__name__)


class ExpediaHarvester(BaseHarvester):
    """Harvester for Expedia public destination data."""

    BASE_URL = "https://www.expedia.com"

    # Expedia property type → travelpurpose tag mapping
    PROPERTY_MAP = {
        "resort": "LEISURE",
        "beach resort": "LEISURE",
        "all-inclusive": "LEISURE",
        "golf resort": "LEISURE",
        "ski resort": "LEISURE",
        "spa hotel": "LEISURE",
        "boutique hotel": "LEISURE",
        "business hotel": "BUSINESS",
        "conference hotel": "BUSINESS",
        "airport hotel": "BUSINESS",
        "extended stay": "SECONDHOME",
        "apartment": "SECONDHOME",
        "condo": "SECONDHOME",
        "serviced apartment": "SECONDHOME",
        "vacation rental": "SECONDHOME",
        "medical hotel": "MEDICAL",
        "wellness retreat": "MEDICAL",
        "cruise": "CRUISE",
        "cruise hotel": "CRUISE",
        "port hotel": "CRUISE",
    }

    @safe_harvest
    def get_city_tags(self, city_name: str, country: str = "") -> list[dict]:
        """
        Get tags for a city from Expedia public destination pages.

        Args:
            city_name: City name
            country: Optional country name

        Returns:
            List of tag dictionaries
        """
        tags = []

        # Expedia destination search URL
        search_query = city_name.replace(" ", "-").lower()
        if country:
            url = f"{self.BASE_URL}/Hotel-Search?destination={search_query}+{country.lower()}"
        else:
            url = f"{self.BASE_URL}/Hotel-Search?destination={search_query}"

        page_tags = self.extract_tags_from_page(url, city_name, "expedia")
        tags.extend(page_tags)

        # Map Expedia property types to travelpurpose tags
        mapped = []
        for tag in tags:
            tag_lower = tag.get("tag", "").lower()
            for prop_type, purpose_tag in self.PROPERTY_MAP.items():
                if prop_type in tag_lower:
                    mapped.append({
                        "tag": purpose_tag,
                        "source": "expedia",
                        "confidence": 0.72,
                        "raw": tag.get("tag", ""),
                    })
                    break

        # Neighborhood/amenity keyword fallback
        expedia_keywords = [
            ("beach", "LEISURE"),
            ("pool", "LEISURE"),
            ("resort", "LEISURE"),
            ("spa", "LEISURE"),
            ("conference", "BUSINESS"),
            ("business center", "BUSINESS"),
            ("airport", "BUSINESS"),
            ("extended stay", "SECONDHOME"),
            ("apartment", "SECONDHOME"),
            ("medical", "MEDICAL"),
            ("wellness", "MEDICAL"),
            ("cruise", "CRUISE"),
            ("port", "CRUISE"),
        ]

        for tag in tags:
            tag_lower = tag.get("tag", "").lower()
            for keyword, purpose_tag in expedia_keywords:
                if keyword in tag_lower:
                    mapped.append({
                        "tag": purpose_tag,
                        "source": "expedia_kw",
                        "confidence": 0.58,
                        "raw": tag.get("tag", ""),
                    })
                    break

        logger.info(
            "Expedia: %s → %d raw tags, %d mapped",
            city_name, len(tags), len(mapped)
        )
        return mapped if mapped else tags
