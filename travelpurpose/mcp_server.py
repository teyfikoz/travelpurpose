"""FastMCP server for TravelPurpose — exposes travel purpose classification to LLM agents."""
from __future__ import annotations


from mcp.server.fastmcp import FastMCP

from . import TravelPurpose, __version__
from .schemas import CityClassificationSchema, CitiesListSchema

mcp = FastMCP(
    "TravelPurpose",
    instructions=(
        f"TravelPurpose v{__version__} — travel purpose classification. "
        "Tools: classify cities by travel purpose (business/leisure/cultural/medical), "
        "search by category, discover business vs leisure destinations."
    ),
)

_tp = TravelPurpose()


@mcp.tool()
def classify_city(city_name: str) -> dict:
    """
    Classify the primary travel purpose for a city.

    Args:
        city_name: Name of the city to classify

    Returns:
        CityClassificationSchema with primary category, tags, and flags
    """
    try:
        result = _tp.classify(city_name)
        return CityClassificationSchema.from_result(result).model_dump()

    except Exception as exc:
        return {"error": str(exc)}


@mcp.tool()
def classify_cities(city_names: list[str]) -> dict:
    """
    Classify travel purpose for multiple cities at once.

    Args:
        city_names: List of city names (up to 50)

    Returns:
        List of classification results for each city
    """
    try:
        city_names = city_names[:50]
        results = []
        for name in city_names:
            try:
                r = _tp.classify(name)
                results.append(CityClassificationSchema.from_result(r).model_dump())
            except Exception:
                results.append({"city": name, "error": "classification failed"})
        return {"total": len(results), "results": results}
    except Exception as exc:
        return {"error": str(exc)}


@mcp.tool()
def search_by_category(
    category: str,
    limit: int = 20,
) -> dict:
    """
    Find cities matching a travel purpose category.

    Args:
        category: 'business' | 'leisure' | 'cultural' | 'medical' | 'religious' | 'student' | 'vfr'
        limit: Max results to return

    Returns:
        CitiesListSchema with matching cities and their details
    """
    try:
        results_raw = _tp.search(category)[:limit]
        cities = [CityClassificationSchema.from_result(r) for r in results_raw]
        return CitiesListSchema(
            category=category,
            cities=[c.model_dump() for c in cities],
            total=len(cities),
            summary=f"{len(cities)} {category} cities found",
        ).model_dump()
    except Exception as exc:
        return {"error": str(exc)}


@mcp.tool()
def search_by_subcategory(subcategory: str, limit: int = 20) -> dict:
    """
    Find cities matching a specific subcategory tag.

    Args:
        subcategory: Specific subcategory tag (e.g. 'tech_hub', 'beach', 'finance', 'museums')
        limit: Max results to return

    Returns:
        List of cities with that subcategory tag
    """
    try:
        results_raw = _tp.search_by_subcategory(subcategory)[:limit]
        cities = [CityClassificationSchema.from_result(r).model_dump() for r in results_raw]
        return {"subcategory": subcategory, "total": len(cities), "cities": cities}
    except Exception as exc:
        return {"error": str(exc)}


@mcp.tool()
def vfr_signal(origin_country: str, destination: str) -> dict:
    """
    Visiting-friends-and-relatives (VFR) likelihood between a traveler's country and a destination.

    Uses UN DESA International Migrant Stock 2024 (country-level diaspora counts, no personal data).

    Args:
        origin_country: Traveler's country of residence, e.g. "Germany"
        destination: Destination city (e.g. "Antalya") or country (e.g. "Turkey")

    Returns:
        Diaspora counts in both directions and level HIGH/MEDIUM/LOW/NONE/DOMESTIC/UNKNOWN
    """
    try:
        return _tp.vfr_signal(origin_country, destination)
    except Exception as exc:
        return {"error": str(exc)}


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
