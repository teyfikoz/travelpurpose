"""
TravelPurpose ML Model Lazy Loader
Lazy-loads ONNX multi-label city classifier from HuggingFace Hub.
Falls back to rule-based DB classify() if unavailable.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

HF_REPO = "teyfikoz/travelpurpose-city-model"
CACHE_DIR = Path.home() / ".cache" / "travelpurpose"
CATEGORIES = ["BUSINESS", "LEISURE", "CULTURAL", "MEDICAL", "RELIGIOUS", "STUDENT", "VFR"]


def _rule_based_fallback(city_name: str) -> dict:
    """Delegate to the existing rule-based classifier."""
    try:
        from . import TravelPurpose
        tp = TravelPurpose()
        result = tp.classify(city_name)
        probs = {cat: 1.0 if cat in result.categories else 0.0 for cat in CATEGORIES}
        return {"probabilities": probs, "primary": result.primary_category, "source": "rule_based"}
    except Exception as exc:
        logger.debug("Rule-based fallback failed: %s", exc)
        return {"probabilities": {cat: 0.0 for cat in CATEGORIES}, "primary": None, "source": "rule_based"}


class CityClassifierLoader:
    """
    Lazy-loads the TravelPurpose ONNX multi-label classifier from HuggingFace Hub.
    Falls back to rule-based DB if unavailable.
    """

    def __init__(self):
        self._sessions: Optional[dict] = None  # category → ort.InferenceSession
        self._vectorizer = None
        self._loaded = False

    def _try_load(self) -> bool:
        if self._loaded:
            return self._sessions is not None
        try:
            from huggingface_hub import hf_hub_download
            import onnxruntime as ort
            import pickle

            CACHE_DIR.mkdir(parents=True, exist_ok=True)

            vec_path = hf_hub_download(repo_id=HF_REPO, filename="vectorizer.pkl", cache_dir=CACHE_DIR)
            with open(vec_path, "rb") as f:
                self._vectorizer = pickle.load(f)

            self._sessions = {}
            for cat in CATEGORIES:
                try:
                    model_path = hf_hub_download(repo_id=HF_REPO, filename=f"model_{cat.lower()}.onnx", cache_dir=CACHE_DIR)
                    self._sessions[cat] = ort.InferenceSession(model_path)
                except Exception:
                    pass

            if not self._sessions:
                raise RuntimeError("No ONNX models loaded")

            self._loaded = True
            logger.info("TravelPurpose city classifier loaded from HuggingFace Hub (%d categories)", len(self._sessions))
            return True
        except ImportError:
            logger.warning("onnxruntime or huggingface_hub not installed; using rule-based fallback")
        except Exception as exc:
            logger.warning("TravelPurpose ML model unavailable (%s); using rule-based fallback", exc)
        self._loaded = True
        return False

    def predict(self, city_name: str) -> dict:
        """
        Predict travel purpose probabilities for a city.
        Returns ML probabilities if model loaded, else binary rule-based result.
        """
        if not self._try_load() or not self._sessions:
            return _rule_based_fallback(city_name)

        try:
            import numpy as np

            text = city_name.lower().replace("-", " ")
            x = self._vectorizer.transform([text]).toarray().astype(np.float32)
            probs: dict[str, float] = {}
            for cat, session in self._sessions.items():
                inp = {session.get_inputs()[0].name: x}
                out = session.run(None, inp)
                # GBC classifier: out[1] is probability array
                prob = float(out[1][0][1]) if len(out) > 1 else float(out[0][0])
                probs[cat] = round(prob, 4)

            primary = max(probs, key=lambda k: probs[k])
            return {"probabilities": probs, "primary": primary, "source": "ml_model"}
        except Exception as exc:
            logger.warning("ML inference failed (%s); falling back to rule-based", exc)
            return _rule_based_fallback(city_name)
