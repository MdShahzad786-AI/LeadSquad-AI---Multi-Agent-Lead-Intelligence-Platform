"""
SCOUT Multi-Agent State Machine Orchestrator
Coordinates graph state transitions across all 10 specialized AI agents.
"""
from typing import Dict, Any, List, Optional, Callable
import logging
from sqlalchemy.orm import Session
from database.db import get_db, init_db
from database.models import Business, Lead, WebsiteVerification, WebsiteAudit
from database.repositories import BusinessRepository, LeadRepository
from workflows.states import ScoutGraphState

from agents.discovery_agent import LeadDiscoveryAgent
from agents.website_verification_agent import WebsiteVerificationAgent
from agents.classification_agent import BusinessClassificationAgent
from agents.website_audit_agent import WebsiteAuditAgent
from agents.qualification_agent import AIQualificationAgent
from agents.scoring_agent import LeadScoringAgent
from agents.email_agent import PersonalizedEmailAgent

logger = logging.getLogger(__name__)


class ScoutGraphOrchestrator:
    """
    Multi-Agent State Machine executing the autonomous lead qualification pipeline.
    """

    def __init__(self):
        self.discovery_agent = LeadDiscoveryAgent()
        self.verification_agent = WebsiteVerificationAgent()
        self.classification_agent = BusinessClassificationAgent()
        self.audit_agent = WebsiteAuditAgent()
        self.qualification_agent = AIQualificationAgent()
        self.scoring_agent = LeadScoringAgent()
        self.email_agent = PersonalizedEmailAgent()
        init_db()

    def run_graph(
        self,
        db: Session,
        initial_state: ScoutGraphState,
        progress_callback: Optional[Callable[[str, float], None]] = None
    ) -> ScoutGraphState:
        """
        Executes the full graph sequence from state initialization to report generation.
        """
        state = initial_state

        def notify(msg: str, pct: float):
            if progress_callback:
                progress_callback(msg, pct)
            logger.info(f"[{int(pct * 100)}%] [Graph Node: {state.current_node}] {msg}")

        # -------------------------------------------------------------
        # Node 1: Lead Discovery
        # -------------------------------------------------------------
        state.current_node = "NODE_DISCOVERY"
        notify(f"Discovering businesses in '{state.location}'...", 0.10)
        try:
            disc_res = self.discovery_agent.discover_leads(
                db=db,
                location=state.location,
                agency_service=state.agency_service,
                categories=state.categories,
                total_limit=state.total_limit,
                min_rating=state.min_rating,
                min_reviews=state.min_reviews
            )
            businesses: List[Business] = disc_res.get("businesses", [])
            state.discovered_business_ids = [b.id for b in businesses]
            state.total_discovered = len(businesses)
        except Exception as e:
            state.errors.append(f"Discovery error: {str(e)}")
            state.is_completed = False
            return state

        if not businesses:
            state.current_node = "COMPLETED_EMPTY"
            state.is_completed = True
            notify("No businesses discovered matching parameters.", 1.0)
            return state

        total_biz = len(businesses)

        # -------------------------------------------------------------
        # Iterative Sub-Graph: Processing each business
        # -------------------------------------------------------------
        for idx, biz in enumerate(businesses):
            base_pct = 0.15 + (0.80 * (idx / total_biz))

            # Node 2: Website Verification
            state.current_node = "NODE_VERIFICATION"
            notify(f"Verifying reachability for '{biz.name}' ({idx+1}/{total_biz})", base_pct)
            verif = self.verification_agent.verify_business_website(db, biz)
            state.verified_business_ids.append(biz.id)

            # Node 3: Business Classification
            state.current_node = "NODE_CLASSIFICATION"
            class_res = self.classification_agent.classify_business(biz, verif)

            # Node 4: Conditional Website Audit (Only if website is accessible)
            audit = None
            if verif.status == "WEBSITE_AVAILABLE" and biz.website_url:
                state.current_node = "NODE_WEBSITE_AUDIT"
                notify(f"Running technical SEO audit: '{biz.name}'", base_pct + 0.03)
                audit = self.audit_agent.audit_business_website(db, biz)
                if audit:
                    state.audited_business_ids.append(biz.id)

            # Node 5: Deep AI Qualification
            state.current_node = "NODE_AI_QUALIFICATION"
            notify(f"Qualifying lead relevance: '{biz.name}'", base_pct + 0.05)
            qual = self.qualification_agent.qualify_lead(
                db=db,
                business=biz,
                agency_service=state.agency_service,
                verification=verif,
                audit=audit
            )
            state.qualified_lead_ids.append(biz.id)

            # Node 6: Explainable Lead Scoring (0-100)
            state.current_node = "NODE_LEAD_SCORING"
            notify(f"Scoring lead: '{biz.name}'", base_pct + 0.07)
            lead = self.scoring_agent.score_lead(
                db=db,
                business=biz,
                agency_service=state.agency_service,
                verification=verif,
                audit=audit
            )
            state.scored_lead_ids.append(lead.id)

            # Node 7: Outreach Email Drafting
            state.current_node = "NODE_EMAIL_DRAFTING"
            notify(f"Drafting outreach email: '{biz.name}'", base_pct + 0.08)
            draft = self.email_agent.generate_draft(db, lead)
            state.draft_ids.append(draft.id)

            # Update metrics
            if lead.lead_score >= 60.0:
                state.total_qualified += 1
            if lead.priority == "High Priority":
                state.high_priority_count += 1
            if "Without Websites" in (lead.classification_category or "") or "Category A" in (lead.classification_category or ""):
                state.no_website_count += 1

        state.current_node = "COMPLETED"
        state.is_completed = True
        notify("Autonomous SCOUT multi-agent cycle complete!", 1.0)
        return state
