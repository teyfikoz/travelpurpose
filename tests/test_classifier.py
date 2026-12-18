"""Tests for travelpurpose classifier."""
import pytest
from travelpurpose import TravelPurpose


@pytest.fixture(scope="module")
def tp():
    return TravelPurpose()


def test_total_cities(tp):
    assert len(tp) >= 400


def test_classify_known(tp):
    r = tp.classify("Istanbul")
    assert r.is_known
    assert r.city == "Istanbul"
    assert r.country == "Turkey"
    assert len(r.tags) >= 1
    assert r.primary_tag in r.tags


def test_classify_unknown(tp):
    r = tp.classify("Atlantis")
    assert not r.is_known
    assert r.primary_tag == "UNKNOWN"
    assert r.primary_category == "UNKNOWN"
    assert r.tags == []
    assert not r.is_business()
    assert r.to_dict()["primary_tag"] == "UNKNOWN"


def test_unknown_not_counted_in_segments(tp):
    from collections import Counter
    seg = Counter(tp.classify(c).primary_tag for c in ["Frankfurt", "Atlantis", "Gotham"])
    assert seg["BUSINESS"] == 1 and seg["UNKNOWN"] == 2


def test_enrichment_tags_are_mapped(tp):
    # BLEISURE/ARTS etc. used to be silently dropped
    assert "BUSINESS" in tp.classify("Milan").tags
    assert "CULTURAL" in tp.classify("Madrid").tags


def test_case_insensitive(tp):
    r1 = tp.classify("istanbul")
    r2 = tp.classify("ISTANBUL")
    assert r1.city == r2.city


def test_search_leisure(tp):
    results = tp.search("LEISURE")
    assert len(results) > 50
    for r in results:
        assert "LEISURE" in r.tags


def test_search_medical(tp):
    results = tp.search("MEDICAL")
    assert len(results) >= 1
    for r in results:
        assert "MEDICAL" in r.tags


def test_search_region(tp):
    europe = tp.search_by_region("Europe")
    assert len(europe) > 100
    for r in europe:
        assert "Europe" in r.region


def test_stats(tp):
    s = tp.stats()
    assert s["total_cities"] >= 400
    assert "BUSINESS" in s["tags"]
    assert "LEISURE" in s["tags"]
    assert "Europe" in s["regions"]


def test_to_dict(tp):
    r = tp.classify("Paris")
    if r.is_known:
        d = r.to_dict()
        assert "city" in d
        assert "primary_tag" in d
        assert "tags" in d


def test_all_tags(tp):
    tags = tp.all_tags()
    assert "BUSINESS" in tags
    assert "LEISURE" in tags


def test_boolean_helpers(tp):
    cities = tp.search("BUSINESS")
    for c in cities[:5]:
        assert c.is_business()


def test_repr(tp):
    assert "TravelPurpose" in repr(tp)
    assert str(len(tp)) in repr(tp)


def test_vfr_signal_city_and_country(tp):
    r = tp.vfr_signal("Germany", "Antalya")
    assert r["destination_country"] == "Turkey" and r["destination_city"] == "Antalya"
    assert r["destination_born_in_origin"] > 1_000_000
    assert r["level"] == "HIGH"
    assert tp.vfr_signal("Germany", "Turkey")["level"] == "HIGH"


def test_vfr_signal_edge_cases(tp):
    assert tp.vfr_signal("France", "Paris")["level"] == "DOMESTIC"
    assert tp.vfr_signal("Narnia", "Paris")["level"] == "UNKNOWN"
    assert tp.vfr_signal("Japan", "Iceland")["level"] == "NONE"
    # every dataset country maps to a UN DESA code
    from travelpurpose.diaspora import country_code
    missing = {c.country for c in tp.search_by_region("") if country_code(c.country) is None}
    assert not missing, missing


def test_evidence_is_exposed_and_consistent(tp):
    r = tp.classify("Geneva")
    assert r.evidence["wikidata_qid"].startswith("Q")
    assert r.evidence["intl_org_hq"] >= 2 and r.has_subcategory("DIPLOMATIC_HUB")
    assert "wikidata" in r.data_source
    assert tp.classify("Atlantis").evidence == {}


def test_evidence_rules_hold_for_every_city(tp):
    # every derived subcategory must be backed by its count
    for c in tp.search_by_region(""):
        e = c.evidence
        if not e:
            continue
        if e["universities"] >= 20:
            assert "EDUCATION" in c.tags, c.city
        if e["max_airport_pax"] >= 40_000_000:
            assert "TRANSIT" in c.tags, c.city
        if e["unesco"] >= 1:
            assert "CULTURAL" in c.tags, c.city


def test_curated_primary_tag_unchanged_by_enrichment(tp):
    assert tp.classify("Antalya").primary_tag == "LEISURE"
    assert tp.classify("Frankfurt").primary_tag == "BUSINESS"
    assert tp.classify("Medina").primary_tag == "RELIGIOUS"
