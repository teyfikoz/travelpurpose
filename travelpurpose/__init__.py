"""
TravelPurpose - City Travel Purpose Classification Library

Three-level taxonomy (426 cities):
  Level 1 — 13 categories : BUSINESS, LEISURE, CULTURAL, TRANSIT, MEDICAL,
                             ADVENTURE, SPORTS, RELIGIOUS, EDUCATION,
                             VFR, NIGHTLIFE, GASTRONOMY, NATURE
  Level 2 — 60+ subcategories (MICE, FINANCE_HUB, DIASPORA_HUB, …)
  Level 3 — 12 traveler profiles (VFR, STUDENT, EXPAT, BLEISURE, …)

Zero required dependencies — TravelPurpose OOP API uses only stdlib.
Optional heavy API (predict_purpose / load) requires: pandas.
"""

__version__ = "3.1.0"
__author__ = "Travel Purpose Contributors"

# ── Zero-dependency OOP API (always available) ────────────────────────────────
from travelpurpose.api import UNKNOWN_CATEGORY, CityResult, TravelPurpose  # noqa: F401

# ── Optional: pandas-based legacy classifier ─────────────────────────────────
try:
    from travelpurpose.classifier import load, predict_purpose, search, tags  # noqa: F401
    _CLASSIFIER_AVAILABLE = True
except ImportError:
    _CLASSIFIER_AVAILABLE = False
    # Provide stubs so imports don't crash; they raise at call-time with a clear message
    def _missing(*a, **kw):
        raise ImportError(
            "travelpurpose legacy classifier requires 'pandas'. "
            "Install it with:  pip install pandas\n"
            "Or use the zero-dep OOP API:  from travelpurpose import TravelPurpose"
        )
    load = predict_purpose = search = tags = _missing  # type: ignore[assignment]

# ── Optional: v2.0 advanced modules (also require pandas + extras) ────────────
try:
    from travelpurpose.explainability import ExplainabilityEngine  # noqa: F401
    from travelpurpose.fingerprint import CityFingerprint  # noqa: F401
    from travelpurpose.synthetic.engine import SyntheticCityConfig, SyntheticCityEngine  # noqa: F401
    from travelpurpose.temporal import TemporalEngine  # noqa: F401
    _V2_AVAILABLE = True
except ImportError:
    _V2_AVAILABLE = False
    ExplainabilityEngine = CityFingerprint = SyntheticCityEngine = SyntheticCityConfig = TemporalEngine = None  # type: ignore[assignment,misc]

__all__ = [
    "UNKNOWN_CATEGORY",
    # OOP API — zero deps, always works
    "TravelPurpose",
    "CityResult",
    # Legacy functional API — needs pandas
    "predict_purpose",
    "tags",
    "search",
    "load",
    # v2.0 advanced — needs pandas + extras
    "ExplainabilityEngine",
    "TemporalEngine",
    "CityFingerprint",
    "SyntheticCityEngine",
    "SyntheticCityConfig",
    # Meta
    "__version__",
    "_CLASSIFIER_AVAILABLE",
    "_V2_AVAILABLE",
]
