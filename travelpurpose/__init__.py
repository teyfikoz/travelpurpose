"""
travelpurpose — City travel purpose classification.

Classify any city as BUSINESS, LEISURE, SECONDHOME, MEDICAL, RELIGIOUS,
CRUISE, or SEAMAN based on a curated dataset of 417 destinations
across 5 global regions.

Usage:
    from travelpurpose import TravelPurpose
    tp = TravelPurpose()
    result = tp.classify("Istanbul")
    print(result.primary_tag)   # MEDICAL
    print(result.tags)          # ['MEDICAL', 'BUSINESS', 'LEISURE']
"""
from .classifier import TravelPurpose
from .models import CityResult, Tag

__version__ = "1.0.0"
__all__ = ["TravelPurpose", "CityResult", "Tag"]
