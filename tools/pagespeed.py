"""
Google PageSpeed Insights API Client
Retrieves Lighthouse performance scores, Core Web Vitals (LCP, CLS, FCP),
SEO metrics, accessibility, and best practices scores.
"""
from typing import Dict, Any, Optional
import requests
import logging
from config.settings import settings

logger = logging.getLogger(__name__)


class GooglePageSpeedClient:
    """Communicates with Google PageSpeed Insights v5 API."""

    PAGESPEED_ENDPOINT = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.GOOGLE_PAGESPEED_API_KEY
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "SCOUT-Audit-Agent/1.0"
        })

    def run_pagespeed_audit(self, url: str, strategy: str = "mobile") -> Dict[str, Any]:
        """
        Runs PageSpeed Insights audit for a URL on 'mobile' or 'desktop'.
        """
        if not url.startswith(("http://", "https://")):
            url = f"https://{url}"

        params = {
            "url": url,
            "strategy": strategy,
            "category": ["performance", "seo", "accessibility", "best-practices"]
        }
        if self.api_key and not self.api_key.startswith("your_"):
            params["key"] = self.api_key

        try:
            resp = self.session.get(self.PAGESPEED_ENDPOINT, params=params, timeout=25)
            if resp.status_code == 200:
                data = resp.json()
                lighthouse = data.get("lighthouseResult", {})
                categories = lighthouse.get("categories", {})
                audits = lighthouse.get("audits", {})

                # Scores are 0.0 to 1.0 in Lighthouse API; normalize to 0-100
                perf_score = round((categories.get("performance", {}).get("score") or 0.0) * 100, 1)
                seo_score = round((categories.get("seo", {}).get("score") or 0.0) * 100, 1)
                a11y_score = round((categories.get("accessibility", {}).get("score") or 0.0) * 100, 1)
                bp_score = round((categories.get("best-practices", {}).get("score") or 0.0) * 100, 1)

                # Core Web Vitals
                lcp = audits.get("largest-contentful-paint", {}).get("numericValue", 0.0) / 1000.0  # seconds
                cls = audits.get("cumulative-layout-shift", {}).get("numericValue", 0.0)
                fcp = audits.get("first-contentful-paint", {}).get("numericValue", 0.0) / 1000.0
                speed_index = audits.get("speed-index", {}).get("numericValue", 0.0) / 1000.0

                return {
                    "success": True,
                    "performance_score": perf_score,
                    "seo_score": seo_score,
                    "accessibility_score": a11y_score,
                    "best_practices_score": bp_score,
                    "core_web_vitals": {
                        "lcp_seconds": round(lcp, 2),
                        "cls": round(cls, 3),
                        "fcp_seconds": round(fcp, 2),
                        "speed_index_seconds": round(speed_index, 2)
                    },
                    "raw_audits": {
                        "render_blocking": audits.get("render-blocking-resources", {}).get("score", 1.0) == 1.0,
                        "unoptimized_images": audits.get("uses-optimized-images", {}).get("score", 1.0) == 1.0,
                    }
                }
            else:
                logger.warning(f"PageSpeed API returned status {resp.status_code}: {resp.text[:200]}")
                return {"success": False, "error": f"HTTP_{resp.status_code}"}

        except Exception as e:
            logger.warning(f"PageSpeed API request failed: {e}")
            return {"success": False, "error": str(e)}
