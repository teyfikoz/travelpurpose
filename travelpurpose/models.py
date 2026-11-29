from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum


class Tag(str, Enum):
    BUSINESS = "BUSINESS"
    LEISURE = "LEISURE"
    SECONDHOME = "SECONDHOME"
    MEDICAL = "MEDICAL"
    RELIGIOUS = "RELIGIOUS"
    CRUISE = "CRUISE"
    SEAMAN = "SEAMAN"


@dataclass
class CityResult:
    city: str
    country: str
    region: str
    tags: List[str]
    primary_tag: str
    is_known: bool = True

    def is_business(self) -> bool:
        return "BUSINESS" in self.tags

    def is_leisure(self) -> bool:
        return "LEISURE" in self.tags

    def is_medical(self) -> bool:
        return "MEDICAL" in self.tags

    def is_religious(self) -> bool:
        return "RELIGIOUS" in self.tags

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
        return f"CityResult(city={self.city!r}, primary={self.primary_tag!r}, tags={self.tags})"
