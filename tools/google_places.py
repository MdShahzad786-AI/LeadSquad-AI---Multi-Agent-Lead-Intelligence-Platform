"""
Google Places API Client
Handles Places search (Text Search & Details) with rate-limiting, error handling,
pagination, field masking, and sandbox mode for local offline development.
"""
from typing import List, Dict, Any, Optional
import time
import logging
import requests
from config.settings import settings

logger = logging.getLogger(__name__)


class GooglePlacesClient:
    """
    Communicates with Google Places API.
    Uses permitted fields, respects attribution and quota limits.
    """
    LEGACY_TEXT_SEARCH_URL = "https://maps.googleapis.com/maps/api/place/textsearch/json"
    LEGACY_DETAILS_URL = "https://maps.googleapis.com/maps/api/place/details/json"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.GOOGLE_PLACES_API_KEY
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "SCOUT-LeadGen-Agent/1.0"
        })

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip() and not self.api_key.startswith("your_"))

    def search_places(
        self,
        query: str,
        location: Optional[str] = None,
        category: Optional[str] = None,
        max_results: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Discovers local businesses matching query and location.
        Falls back to realistic labelled sandbox records if API key is not configured.
        """
        if not self.is_configured:
            logger.warning("[GooglePlacesClient] No API key configured. Utilizing labelled sandbox data for local verification.")
            return self._get_sandbox_leads(query=query, location=location or "Dubai, UAE", category=category, max_results=max_results)

        full_query = f"{category or ''} {query} {location or ''}".strip()
        params = {
            "query": full_query,
            "key": self.api_key
        }

        results: List[Dict[str, Any]] = []
        next_page_token = None

        while len(results) < max_results:
            if next_page_token:
                params["pagetoken"] = next_page_token
                time.sleep(2)  # Google requires a short delay before next_page_token becomes valid

            try:
                resp = self.session.get(self.LEGACY_TEXT_SEARCH_URL, params=params, timeout=10)
                data = resp.json()

                if data.get("status") not in ("OK", "ZERO_RESULTS"):
                    logger.error(f"Google Places API error status: {data.get('status')} - {data.get('error_message')}")
                    break

                items = data.get("results", [])
                for item in items:
                    place_id = item.get("place_id")
                    # Fetch details for phone and website if available
                    details = self._get_place_details(place_id) if place_id else {}
                    
                    parsed = self._normalize_place_record(item, details, location, category)
                    results.append(parsed)
                    if len(results) >= max_results:
                        break

                next_page_token = data.get("next_page_token")
                if not next_page_token:
                    break

            except Exception as e:
                logger.exception(f"Error fetching from Google Places API: {e}")
                break

        return results

    def _get_place_details(self, place_id: str) -> Dict[str, Any]:
        """Fetches website and formatted phone number using Place Details."""
        if not self.is_configured:
            return {}
        try:
            params = {
                "place_id": place_id,
                "fields": "website,formatted_phone_number,url,opening_hours",
                "key": self.api_key
            }
            resp = self.session.get(self.LEGACY_DETAILS_URL, params=params, timeout=8)
            data = resp.json()
            if data.get("status") == "OK":
                return data.get("result", {})
        except Exception as e:
            logger.warning(f"Could not fetch details for place {place_id}: {e}")
        return {}

    def _normalize_place_record(
        self,
        item: Dict[str, Any],
        details: Dict[str, Any],
        location: Optional[str],
        category: Optional[str]
    ) -> Dict[str, Any]:
        """Normalizes Google Places response into standard SCOUT business dictionary."""
        website_url = details.get("website")
        phone = details.get("formatted_phone_number")
        maps_url = details.get("url") or f"https://www.google.com/maps/place/?q=place_id:{item.get('place_id')}"
        
        # Parse city from formatted_address or default to provided location
        address = item.get("formatted_address", "")
        city = location.split(",")[0].strip() if location else "Unknown"

        return {
            "place_id": item.get("place_id"),
            "name": item.get("name", "Unknown Business"),
            "category": category or (item.get("types", ["Business"])[0].replace("_", " ").title()),
            "address": address,
            "city": city,
            "country": location.split(",")[-1].strip() if (location and "," in location) else "UAE",
            "phone": phone,
            "website_url": website_url,
            "maps_url": maps_url,
            "rating": float(item.get("rating", 0.0)) if item.get("rating") else None,
            "review_count": int(item.get("user_ratings_total", 0)),
            "business_status": item.get("business_status", "OPERATIONAL"),
            "price_level": item.get("price_level"),
            "discovery_source": "google_places_api",
            "is_sandbox_data": False,
            "raw_discovery_data": {
                "types": item.get("types", []),
                "vicinity": item.get("vicinity")
            }
        }

    def _get_sandbox_leads(
        self,
        query: str,
        location: str,
        category: Optional[str],
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Labelled sandbox data for local development and testing when no Google API Key is provided.
        Includes businesses without websites and businesses with existing websites for audit verification.
        Generates category-specific records with unique identifiers.
        """
        loc_prefix = location.split(",")[0].strip()
        cat = category or "Local Business"
        cat_slug = cat.lower().replace(" ", "_").replace("&", "and")

        # Create realistic sandbox businesses tailored to the category
        candidates = [
            {
                "place_id": f"sandbox_{cat_slug}_1_{loc_prefix.lower()}",
                "name": f"Prime {cat} of {loc_prefix}",
                "category": cat,
                "address": f"14 Al Wasl Road, {loc_prefix}",
                "city": loc_prefix,
                "country": "UAE",
                "phone": "+971 4 344 1122",
                "website_url": None,  # No website found
                "maps_url": f"https://maps.google.com/?cid=sandbox_{cat_slug}_1",
                "rating": 4.7,
                "review_count": 142,
                "business_status": "OPERATIONAL",
                "discovery_source": "sandbox_sample_data",
                "is_sandbox_data": True,
                "raw_discovery_data": {"note": f"Sample {cat} without official website"}
            },
            {
                "place_id": f"sandbox_{cat_slug}_2_{loc_prefix.lower()}",
                "name": f"Elite {cat} Specialists",
                "category": cat,
                "address": f"Al Razi Medical & Commercial Complex, {loc_prefix}",
                "city": loc_prefix,
                "country": "UAE",
                "phone": "+971 4 362 5500",
                "website_url": None,  # No website found
                "maps_url": f"https://maps.google.com/?cid=sandbox_{cat_slug}_2",
                "rating": 4.9,
                "review_count": 89,
                "business_status": "OPERATIONAL",
                "discovery_source": "sandbox_sample_data",
                "is_sandbox_data": True,
                "raw_discovery_data": {"note": f"High-rated {cat} without website"}
            },
            {
                "place_id": f"sandbox_{cat_slug}_3_{loc_prefix.lower()}",
                "name": f"{loc_prefix} Central {cat} Center",
                "category": cat,
                "address": f"Business Bay Tower 2, {loc_prefix}",
                "city": loc_prefix,
                "country": "UAE",
                "phone": "+971 4 288 7744",
                "website_url": "https://example.com/central",  # Existing website needing audit
                "maps_url": f"https://maps.google.com/?cid=sandbox_{cat_slug}_3",
                "rating": 4.3,
                "review_count": 64,
                "business_status": "OPERATIONAL",
                "discovery_source": "sandbox_sample_data",
                "is_sandbox_data": True,
                "raw_discovery_data": {"note": f"{cat} with existing website"}
            },
            {
                "place_id": f"sandbox_{cat_slug}_4_{loc_prefix.lower()}",
                "name": f"Apex {cat} Studio",
                "category": cat,
                "address": f"Barsha Heights, {loc_prefix}",
                "city": loc_prefix,
                "country": "UAE",
                "phone": "+971 4 456 9900",
                "website_url": "https://example.com",  # Modern existing website
                "maps_url": f"https://maps.google.com/?cid=sandbox_{cat_slug}_4",
                "rating": 4.6,
                "review_count": 210,
                "business_status": "OPERATIONAL",
                "discovery_source": "sandbox_sample_data",
                "is_sandbox_data": True,
                "raw_discovery_data": {"note": f"Modern {cat} with healthy online presence", "is_modern": True}
            },
            {
                "place_id": f"sandbox_{cat_slug}_5_{loc_prefix.lower()}",
                "name": f"Royal {cat} & Services",
                "category": cat,
                "address": f"Marina Walk, {loc_prefix}",
                "city": loc_prefix,
                "country": "UAE",
                "phone": "+971 4 551 2233",
                "website_url": None,  # No website found
                "maps_url": f"https://maps.google.com/?cid=sandbox_{cat_slug}_5",
                "rating": 4.8,
                "review_count": 178,
                "business_status": "OPERATIONAL",
                "discovery_source": "sandbox_sample_data",
                "is_sandbox_data": True,
                "raw_discovery_data": {"note": f"Popular {cat} without website"}
            }
        ]

        return candidates[:max_results]
