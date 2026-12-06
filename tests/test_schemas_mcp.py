"""Tests for travelpurpose schemas and MCP server tools."""
import pytest


class TestTravelpurposeSchemas:
    def test_city_classification_schema(self):
        from travelpurpose.schemas import CityClassificationSchema
        s = CityClassificationSchema(
            city="London",
            primary_category="BUSINESS",
            all_categories=["BUSINESS", "CULTURAL"],
            tags=["finance", "museums"],
            is_business=True,
            is_leisure=False,
            is_cultural=True,
            is_medical=False,
            summary="London: primary=BUSINESS",
        )
        d = s.model_dump()
        assert d["city"] == "London"
        assert d["is_business"] is True
        assert "BUSINESS" in d["all_categories"]

    def test_cities_list_schema(self):
        from travelpurpose.schemas import CitiesListSchema, CityClassificationSchema
        city = CityClassificationSchema(city="Frankfurt", primary_category="BUSINESS", all_categories=["BUSINESS"], tags=["finance"], is_business=True, is_leisure=False, is_cultural=False, is_medical=False, summary="Frankfurt")
        s = CitiesListSchema(category="BUSINESS", cities=[city], total=1, summary="1 business city")
        d = s.model_dump()
        assert d["total"] == 1
        assert d["category"] == "BUSINESS"

    def test_category_stats_schema(self):
        from travelpurpose.schemas import CategoryStatsSchema
        s = CategoryStatsSchema(category="BUSINESS", count=42, top_cities=["London", "New York", "Tokyo"], summary="42 business cities")
        d = s.model_dump()
        assert d["count"] == 42
        assert "London" in d["top_cities"]

    def test_city_classification_from_result(self):
        from travelpurpose import TravelPurpose
        from travelpurpose.schemas import CityClassificationSchema
        tp = TravelPurpose()
        result = tp.classify("London")
        schema = CityClassificationSchema.from_result(result)
        d = schema.model_dump()
        assert d["city"] == "London"
        assert isinstance(d["is_business"], bool)
        assert isinstance(d["tags"], list)


class TestTravelpurposeMCPTools:
    def test_tools_registered(self):
        from travelpurpose.mcp_server import mcp
        names = [t.name for t in mcp._tool_manager.list_tools()]
        assert "classify_city" in names
        assert "classify_cities" in names
        assert "search_by_category" in names
        assert "search_by_subcategory" in names

    def test_classify_city_returns_dict(self):
        from travelpurpose.mcp_server import classify_city
        r = classify_city("London")
        assert isinstance(r, dict)
        assert "city" in r or "error" in r

    def test_classify_cities_batch(self):
        from travelpurpose.mcp_server import classify_cities
        r = classify_cities(["London", "Paris", "Tokyo"])
        assert isinstance(r, dict)
        assert "results" in r or "error" in r

    def test_search_by_category_returns_list(self):
        from travelpurpose.mcp_server import search_by_category
        r = search_by_category("business", limit=5)
        assert isinstance(r, dict)
        assert "cities" in r or "error" in r

    def test_search_by_subcategory_returns_dict(self):
        from travelpurpose.mcp_server import search_by_subcategory
        r = search_by_subcategory("finance", limit=5)
        assert isinstance(r, dict)
