"""
SCOUT Workflow State Definitions
Defines typed states for the multi-agent execution graph.
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class ScoutGraphState(BaseModel):
    """
    Immutable state passed across graph nodes during the autonomous lead lifecycle.
    """
    location: str
    agency_service: str
    categories: List[str] = Field(default_factory=list)
    total_limit: int = 10
    min_rating: Optional[float] = None
    min_reviews: Optional[int] = None

    # Step & Flow Control
    current_node: str = "INITIALIZED"
    is_completed: bool = False
    errors: List[str] = Field(default_factory=list)

    # Entity Tracking (IDs preserved in persistent storage)
    discovered_business_ids: List[int] = Field(default_factory=list)
    verified_business_ids: List[int] = Field(default_factory=list)
    audited_business_ids: List[int] = Field(default_factory=list)
    qualified_lead_ids: List[int] = Field(default_factory=list)
    scored_lead_ids: List[int] = Field(default_factory=list)
    draft_ids: List[int] = Field(default_factory=list)
    report_ids: List[int] = Field(default_factory=list)

    # Summary Metrics
    total_discovered: int = 0
    total_qualified: int = 0
    high_priority_count: int = 0
    no_website_count: int = 0
