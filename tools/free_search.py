"""
Free Public Business Search Client (No API Key Required)
Queries OpenStreetMap Nominatim and public web search results to discover real local businesses
for Free Demo Mode without requiring a Google Places API key or billing card.
"""
from typing import List, Dict, Any, Optional
import logging
import re
import urllib.parse
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class FreePublicSearchClient:
    """
    Zero-key business discovery client using OpenStreetMap Nominatim
    and DuckDuckGo public HTML search.
    """

    NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
    DDG_HTML_URL = "https://html.duckduckgo.com/html/"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "LeadSquad-AI/1.0 (business-prospecting-demo)"
        })

    def search_businesses(
        self,
        location: str,
        category: Optional[str] = None,
        max_results: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        Searches OpenStreetMap Nominatim and public web directories for real businesses.
        Returns normalized business dictionaries compatible with BusinessRepository.
        """
        cat = (category or "Local Business").strip()
        city = location.split(",")[0].strip() if location else "Unknown"
        country = location.split(",")[-1].strip() if (location and "," in location) else ""

        results: List[Dict[str, Any]] = []
        seen_names = set()

        # 1. OpenStreetMap Nominatim (real mapped places with extratags)
        osm_items = self._search_nominatim(query=f"{cat} in {location}", city=city, country=country, category=cat, limit=max_results)
        for item in osm_items:
            key = item["name"].strip().lower()
            if key and key not in seen_names:
                seen_names.add(key)
                results.append(item)

        # 2. Supplement with public web search if needed
        if len(results) < max_results:
            web_items = self._search_duckduckgo(
                query=f"{cat} {location}",
                city=city,
                country=country,
                category=cat,
                limit=max_results - len(results),
            )
            for item in web_items:
                key = item["name"].strip().lower()
                if key and key not in seen_names:
                    seen_names.add(key)
                    results.append(item)

        return results[:max_results]

    def _search_nominatim(
        self,
        query: str,
        city: str,
        country: str,
        category: str,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        try:
            resp = self.session.get(
                self.NOMINATIM_URL,
                params={
                    "q": query,
                    "format": "json",
                    "addressdetails": 1,
                    "extratags": 1,
                    "limit": min(limit, 20),
                },
                timeout=8,
            )
            if resp.status_code != 200:
                return items
            data = resp.json()
            for entry in data:
                name = (entry.get("name") or "").strip()
                if not name:
                    continue
                extratags = entry.get("extratags") or {}
                addr_details = entry.get("address") or {}
                website = extratags.get("website") or extratags.get("contact:website") or extratags.get("url")
                phone = extratags.get("phone") or extratags.get("contact:phone") or extratags.get("contact:mobile")
                osm_type = entry.get("osm_type", "node")
                osm_id = entry.get("osm_id")
                place_id = f"osm_{osm_type}_{osm_id}" if osm_id else None
                maps_url = (
                    f"https://www.openstreetmap.org/{osm_type}/{osm_id}"
                    if osm_id
                    else f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote_plus(name + ' ' + city)}"
                )
                items.append({
                    "place_id": place_id,
                    "name": name,
                    "category": category,
                    "address": entry.get("display_name") or city,
                    "city": addr_details.get("city") or addr_details.get("town") or addr_details.get("state_district") or city,
                    "country": addr_details.get("country") or country or "India",
                    "phone": phone,
                    "website_url": website,
                    "maps_url": maps_url,
                    "rating": None,
                    "review_count": 0,
                    "business_status": "OPERATIONAL",
                    "discovery_source": "free_public_search",
                    "is_sandbox_data": False,
                    "raw_discovery_data": {"source": "openstreetmap_nominatim", "extratags": extratags},
                })
        except Exception as exc:
            logger.warning(f"[FreePublicSearchClient] Nominatim query failed: {exc}")
        return items

    def _search_duckduckgo(
        self,
        query: str,
        city: str,
        country: str,
        category: str,
        limit: int = 8,
    ) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        skip_domains = {
            "tripadvisor.", "zomato.", "swiggy.", "justdial.", "sulekha.",
            "yelp.", "facebook.", "instagram.", "youtube.", "wikipedia.",
            "linkedin.", "magicpin.", "indiamart.", "practo.",
        }
        try:
            resp = self.session.post(
                self.DDG_HTML_URL,
                data={"q": query},
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                },
                timeout=8,
            )
            if resp.status_code != 200:
                return items
            soup = BeautifulSoup(resp.text, "html.parser")
            for res in soup.select(".result"):
                if len(items) >= limit:
                    break
                title_el = res.select_one(".result__title a")
                snippet_el = res.select_one(".result__snippet")
                if not title_el:
                    continue
                raw_title = title_el.get_text(strip=True)
                href = title_el.get("href") or ""
                snippet = snippet_el.get_text(strip=True) if snippet_el else ""

                # Skip generic listicle articles like "Top 10 Best Restaurants..."
                if re.search(r"\b(top\s*\d+|best\s+\d+|10\s+best|list\s+of)\b", raw_title, re.IGNORECASE):
                    continue

                clean_url = self._extract_target_url(href)
                domain_lower = (clean_url or "").lower()
                is_aggregator = any(d in domain_lower for d in skip_domains)

                clean_name = re.split(r"\s[-|–—]\s", raw_title)[0].strip()
                if len(clean_name) < 3 or len(clean_name) > 80:
                    continue

                phone_match = re.search(r"(?:\+?\d[\d\s\-]{7,14}\d)", snippet)
                phone = phone_match.group(0).strip() if phone_match else None

                items.append({
                    "place_id": f"web_{abs(hash(clean_name.lower() + city.lower())) % 10**10}",
                    "name": clean_name,
                    "category": category,
                    "address": snippet[:160] if snippet else f"{city}",
                    "city": city,
                    "country": country or "India",
                    "phone": phone,
                    "website_url": None if is_aggregator else clean_url,
                    "maps_url": f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote_plus(clean_name + ' ' + city)}",
                    "rating": None,
                    "review_count": 0,
                    "business_status": "OPERATIONAL",
                    "discovery_source": "free_public_search",
                    "is_sandbox_data": False,
                    "raw_discovery_data": {"source": "public_web_search", "url": clean_url},
                })
        except Exception as exc:
            logger.warning(f"[FreePublicSearchClient] Public web search failed: {exc}")
        return items

    @staticmethod
    def _extract_target_url(href: str) -> Optional[str]:
        if not href:
            return None
        if "uddg=" in href:
            parsed = urllib.parse.urlparse(href)
            qs = urllib.parse.parse_qs(parsed.query)
            if "uddg" in qs:
                return qs["uddg"][0]
        if href.startswith("http"):
            return href
        return None
