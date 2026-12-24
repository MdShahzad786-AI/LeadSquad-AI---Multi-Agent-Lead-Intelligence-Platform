"""
Lead Discovery Agent
Discovers businesses based on location, agency service, and categories using Google Places.
Handles deduplication, filtering by rating/review count, and persists into the database.
"""
from typing import List, Dict, Any, Optional
import logging
from sqlalchemy.orm import Session
from tools.google_places import GooglePlacesClient
from tools.free_search import FreePublicSearchClient
from database.repositories import BusinessRepository, ApiUsageRepository
from database.models import Business

logger = logging.getLogger(__name__)


class LeadDiscoveryAgent:
    """
    Agent responsible for finding potential business leads matching
    location and service preferences.
    """

    DEFAULT_CATEGORIES = [
        "Restaurants",
        "Gyms and Fitness Centers",
        "Dentists and Clinics",
        "Hotels",
        "Salons and Spas",
        "Real Estate Agencies",
        "Retail Stores",
        "Automotive Businesses"
    ]

    def __init__(self, places_client: Optional[GooglePlacesClient] = None, free_client: Optional[FreePublicSearchClient] = None):
        self.places_client = places_client or GooglePlacesClient()
        self.free_client = free_client or FreePublicSearchClient()

    def discover_leads(
        self,
        db: Session,
        location: str,
        agency_service: str,
        categories: Optional[List[str]] = None,
        limit_per_category: int = 5,
        total_limit: int = 20,
        min_rating: Optional[float] = None,
        min_reviews: Optional[int] = None,
        search_radius_km: float = 10.0,
        use_free_search: bool = False,
        places_api_key: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Executes business discovery workflow.
        Returns discovery summary and list of stored Business entities.
        """
        selected_categories = categories if categories and len(categories) > 0 else self.DEFAULT_CATEGORIES
        discovered_businesses: List[Business] = []
        skipped_count = 0
        new_count = 0
        updated_count = 0

        logger.info(f"Starting Lead Discovery: Location='{location}', Service='{agency_service}', Categories={len(selected_categories)}")

        active_places_client = GooglePlacesClient(api_key=places_api_key) if places_api_key else self.places_client
        data_source_mode = "live_api" if active_places_client.is_configured and not use_free_search else "sandbox"

        for category in selected_categories:
            if len(discovered_businesses) >= total_limit:
                break

            # Search places
            remaining = total_limit - len(discovered_businesses)
            batch_size = min(limit_per_category, remaining)

            places: List[Dict[str, Any]] = []
            if use_free_search and not places_api_key:
                places = self.free_client.search_businesses(
                    location=location,
                    category=category,
                    max_results=batch_size,
                )
                if places:
                    data_source_mode = "free_public_search"
                else:
                    data_source_mode = "sandbox_fallback"

            if not places:
                places = active_places_client.search_places(
                    query=f"{category} in {location}",
                    location=location,
                    category=category,
                    max_results=batch_size
                )
                if active_places_client.is_configured and not use_free_search:
                    data_source_mode = "live_api"

            # Log API consumption
            ApiUsageRepository.log(
                db=db,
                api_name="google_places",
                endpoint="search_places",
                units=1
            )

            for place_data in places:
                # Apply optional rating and review count filters
                if min_rating and (place_data.get("rating") or 0.0) < min_rating:
                    skipped_count += 1
                    continue
                if min_reviews and (place_data.get("review_count") or 0) < min_reviews:
                    skipped_count += 1
                    continue

                # Check if business already exists in this workspace owner scope
                place_data["user_id"] = user_id
                existing = None
                if place_data.get("place_id"):
                    q = db.query(Business).filter(Business.place_id == place_data["place_id"])
                    q = q.filter(Business.user_id == user_id) if user_id is not None else q.filter(Business.user_id.is_(None))
                    existing = q.first()
                if not existing and place_data.get("name"):
                    q = db.query(Business).filter(Business.name == place_data["name"])
                    if place_data.get("city"):
                        q = q.filter(Business.city == place_data["city"])
                    q = q.filter(Business.user_id == user_id) if user_id is not None else q.filter(Business.user_id.is_(None))
                    existing = q.first()

                if existing:
                    updated_count += 1
                else:
                    new_count += 1

                # Persist / Upsert into DB
                business = BusinessRepository.upsert_business(db, place_data)
                discovered_businesses.append(business)

                if len(discovered_businesses) >= total_limit:
                    break

        db.commit()

        return {
            "status": "success",
            "location": location,
            "agency_service": agency_service,
            "data_source_mode": data_source_mode,
            "total_found": len(discovered_businesses),
            "new_leads_added": new_count,
            "existing_leads_updated": updated_count,
            "leads_skipped_by_filters": skipped_count,
            "businesses": discovered_businesses
        }
