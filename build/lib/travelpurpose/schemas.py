"""Pydantic v2 schemas for TravelPurpose — MCP + FastAPI integration."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class CityClassificationSchema(BaseModel):
    city: str
    primary_category: str
    all_categories: list[str]
    tags: list[str]
    is_business: bool
    is_leisure: bool
    is_cultural: bool
    is_medical: bool
    summary: str

    @classmethod
    def from_result(cls, result) -> "CityClassificationSchema":
        # tags and primary_category may be attributes OR methods depending on CityResult version
        tags = result.tags() if callable(result.tags) else result.tags
        primary = result.primary_category() if callable(result.primary_category) else result.primary_category
        return cls(
            city=result.city,
            primary_category=primary,
            all_categories=result.categories,
            tags=tags,
            is_business=result.is_business(),
            is_leisure=result.is_leisure(),
            is_cultural=result.is_cultural(),
            is_medical=result.is_medical(),
            summary=f"{result.city}: primary={primary}, tags={tags}",
        )


class CitiesListSchema(BaseModel):
    category: str
    cities: list[CityClassificationSchema]
    total: int
    summary: str


class CategoryStatsSchema(BaseModel):
    category: str
    count: int
    top_cities: list[str]
    summary: str


__all__ = [
    "CityClassificationSchema",
    "CitiesListSchema",
    "CategoryStatsSchema",
]
