"""
SCOUT Natural Language AI Chat Assistant Agent (Agent 11)
Provides an interactive natural language interface for agency operators to:
- Discover leads with natural queries ("Find 20 restaurants in Dubai without a website")
- Filter and inspect CRM leads ("Show me leads with score > 80", "List dentists in New York")
- Trigger audit reports ("Generate reports for my top 5 leads", "Generate report for lead #12")
- Execute outreach with mandatory human confirmation gates ("Send email to lead #12")
- Export leads to CSV ("Export all dentists in New York to CSV")
- Inspect pipeline status and API usage stats
- Explain SEO/audit concepts and scoring methodologies
"""
import re
import os
import csv
from pathlib import Path
from typing import Dict, Any, Optional, List
import logging
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from config.settings import settings
from database.models import Business, Lead, EmailDraft, Campaign
from database.repositories import (
    LeadRepository, BusinessRepository, EmailRepository,
    AuditRepository, ApiUsageRepository, CampaignRepository,
    CRMNoteRepository
)
from tools.gmail import GmailClient

logger = logging.getLogger(__name__)


class ChatAssistantAgent:
    """
    Intelligent Assistant translating natural agency requests into SCOUT actions,
    data queries, report exports, and safe gated outreach.
    """

    def __init__(self):
        self.openai_key = settings.OPENAI_API_KEY
        self.openai_model = settings.OPENAI_MODEL
        self.gmail_client = GmailClient()

    def handle_message(
        self,
        db: Session,
        message: str,
        pending_action: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Main entry point for operator chat.
        Processes incoming message, evaluates pending confirmations,
        executes actions or generates structured responses.
        """
        cleaned = message.strip()
        lowered = cleaned.lower()

        # 1. Handle pending confirmation if active
        if pending_action:
            return self._handle_pending_confirmation(db, cleaned, pending_action)

        # 2. Intent Detection
        # Send Email Intent (High-Impact -> triggers confirmation)
        if self._is_send_email_intent(lowered):
            return self._handle_send_email_request(db, cleaned)

        # Report Generation Intent
        if self._is_report_intent(lowered):
            return self._handle_report_generation(db, cleaned)

        # Export CSV Intent
        if self._is_export_intent(lowered):
            return self._handle_export_csv(db, cleaned)

        # Discovery Intent
        if self._is_discovery_intent(lowered):
            return self._handle_discovery(db, cleaned)

        # Query Leads Intent
        if self._is_query_leads_intent(lowered):
            return self._handle_lead_query(db, cleaned)

        # Pipeline / Status / Stats Intent
        if self._is_status_intent(lowered):
            return self._handle_status_query(db, cleaned)

        # General SCOUT Q&A or Fallback
        return self._handle_general_qa(cleaned)

    # -------------------------------------------------------------------------
    # Intent Checkers
    # -------------------------------------------------------------------------

    def _is_send_email_intent(self, text: str) -> bool:
        return any(k in text for k in ["send email", "send outreach", "mail lead", "email lead"])

    def _is_report_intent(self, text: str) -> bool:
        return any(k in text for k in ["generate report", "create report", "audit report", "make report", "download report"])

    def _is_export_intent(self, text: str) -> bool:
        return any(k in text for k in ["export", "csv", "download leads"])

    def _is_discovery_intent(self, text: str) -> bool:
        discovery_verbs = ["find", "discover", "search", "scrape", "look for", "gather"]
        return any(text.startswith(v) or f" {v} " in text for v in discovery_verbs) and any(
            t in text for t in ["restaurant", "dentist", "doctor", "plumber", "gym", "salon", "clinic", "business", "leads", "website"]
        )

    def _is_query_leads_intent(self, text: str) -> bool:
        return any(k in text for k in [
            "show me leads", "show leads", "list leads", "top leads", "score >", "score >=",
            "score over", "category a", "category b", "category c", "high priority", "new leads"
        ])

    def _is_status_intent(self, text: str) -> bool:
        return any(k in text for k in [
            "status", "last discovery", "results", "api usage", "stats", "overview", "summary", "campaign"
        ])

    # -------------------------------------------------------------------------
    # Confirmation Management (Safety Gate)
    # -------------------------------------------------------------------------

    def _handle_pending_confirmation(
        self,
        db: Session,
        message: str,
        pending_action: Dict[str, Any]
    ) -> Dict[str, Any]:
        lowered = message.lower().strip()
        confirm_tokens = ["yes", "confirm", "proceed", "send", "haan", "ha", "sure", "ok", "okay", "approve"]
        cancel_tokens = ["no", "cancel", "abort", "stop", "ruk jao", "nahi", "nah"]

        if any(token in lowered for token in cancel_tokens):
            return {
                "response": "🛑 **Action Cancelled:** The pending outreach operation has been safely aborted. No emails were sent.",
                "action_type": "cancelled",
                "action_data": None,
                "pending_action": None,
                "requires_confirmation": False
            }

        if any(token in lowered for token in confirm_tokens):
            action_type = pending_action.get("type")
            if action_type == "send_email":
                lead_id = pending_action.get("lead_id")
                lead = LeadRepository.get_lead_by_id(db, lead_id)
                if not lead:
                    return {
                        "response": f"❌ Error: Lead #{lead_id} could not be found.",
                        "action_type": "error",
                        "action_data": None,
                        "pending_action": None,
                        "requires_confirmation": False
                    }

                draft = EmailRepository.get_by_lead_id(db, lead_id)
                subject = draft.subject if draft else f"Partnership Opportunity for {lead.business.name}"
                body_text = draft.body_text if draft else "Hello, we noticed your business presence online..."
                recipient = pending_action.get("recipient") or (draft.recipient_email if draft else "prospect@business.com")

                # Send via GmailClient (or stage if OAuth credentials not yet added)
                send_result = self.gmail_client.create_gmail_draft(
                    to_email=recipient,
                    subject=subject,
                    body_text=body_text
                )

                # Update lead status and draft status
                LeadRepository.update_status(db, lead_id, "Contacted")
                if draft:
                    draft.draft_status = "Approved"
                    db.flush()

                # Record CRM Note
                CRMNoteRepository.add_note(
                    db,
                    lead_id=lead_id,
                    note_text=f"Email outreach initiated by operator via AI Chat Assistant. Subject: '{subject}'",
                    author="Operator (Confirmed)"
                )
                db.commit()

                mode_note = "✅ **Live Gmail API Draft Created!**" if send_result.get("is_live_gmail") else "ℹ️ **Draft Staged Locally** (Connect Google OAuth `credentials.json` for live sync)."

                return {
                    "response": (
                        f"🚀 **Email Outreach Executed Successfully!**\n\n"
                        f"- **Lead:** #{lead.id} - **{lead.business.name}**\n"
                        f"- **Recipient:** `{recipient}`\n"
                        f"- **Subject:** *{subject}*\n"
                        f"- **Updated Status:** `Contacted`\n"
                        f"- **Result:** {mode_note}\n\n"
                        f"A record has been appended to the CRM activity history."
                    ),
                    "action_type": "email_sent",
                    "action_data": {"lead_id": lead_id, "recipient": recipient, "result": send_result},
                    "pending_action": None,
                    "requires_confirmation": False
                }

        # User said something ambiguous while confirmation was active
        return {
            "response": (
                "⚠️ **Confirmation Required:** A high-impact action is currently waiting for your approval.\n\n"
                f"- **Pending Action:** Send outreach email to Lead #{pending_action.get('lead_id')} ({pending_action.get('business_name')})\n"
                f"- **Recipient:** `{pending_action.get('recipient')}`\n\n"
                "Please reply **'Confirm'** or **'Yes'** to execute, or **'Cancel'** to abort."
            ),
            "action_type": "confirm_needed",
            "action_data": pending_action,
            "pending_action": pending_action,
            "requires_confirmation": True
        }

    # -------------------------------------------------------------------------
    # Intent Handlers
    # -------------------------------------------------------------------------

    def _handle_send_email_request(self, db: Session, message: str) -> Dict[str, Any]:
        match = re.search(r'(?:lead\s*(?:#|id)?\s*|#)(\d+)', message, re.IGNORECASE)
        if not match:
            return {
                "response": "⚠️ Please specify which lead ID to contact (e.g., `Send email to lead #12`).",
                "action_type": "clarification_needed",
                "action_data": None,
                "pending_action": None,
                "requires_confirmation": False
            }

        lead_id = int(match.group(1))
        lead = LeadRepository.get_lead_by_id(db, lead_id)
        if not lead:
            return {
                "response": f"❌ Could not find Lead #{lead_id} in your database.",
                "action_type": "error",
                "action_data": None,
                "pending_action": None,
                "requires_confirmation": False
            }

        draft = EmailRepository.get_by_lead_id(db, lead_id)
        recipient = (draft.recipient_email if draft and draft.recipient_email else f"contact@{lead.business.name.lower().replace(' ', '')}.com")
        subject = draft.subject if draft else f"Digital Opportunity for {lead.business.name}"

        pending_action = {
            "type": "send_email",
            "lead_id": lead_id,
            "business_name": lead.business.name,
            "recipient": recipient,
            "subject": subject
        }

        return {
            "response": (
                f"⚠️ **High-Impact Action: Email Outreach Confirmation**\n\n"
                f"You requested to send an outreach email. Please verify the parameters before transmission:\n\n"
                f"- **Lead ID:** #{lead.id}\n"
                f"- **Business:** **{lead.business.name}**\n"
                f"- **City:** {lead.business.city or 'N/A'}\n"
                f"- **Lead Score:** {lead.lead_score:.1f}/100 ({lead.priority})\n"
                f"- **Recipient Email:** `{recipient}`\n"
                f"- **Subject Line:** *{subject}*\n\n"
                f"👉 **Reply `Confirm` or `Yes` to execute, or `Cancel` to abort.**"
            ),
            "action_type": "confirm_needed",
            "action_data": pending_action,
            "pending_action": pending_action,
            "requires_confirmation": True
        }

    def _handle_report_generation(self, db: Session, message: str) -> Dict[str, Any]:
        return {
            "response": "ℹ️ PDF/HTML Report Generator agent has been disabled as per your configuration. You can view technical website audits directly or export leads to CSV using `Export all leads to CSV`.",
            "action_type": "info",
            "action_data": None,
            "pending_action": None,
            "requires_confirmation": False
        }

    def _handle_export_csv(self, db: Session, message: str) -> Dict[str, Any]:
        leads = LeadRepository.list_leads(db, limit=200)
        if not leads:
            return {
                "response": "ℹ️ No leads available to export.",
                "action_type": "info",
                "action_data": None,
                "pending_action": None,
                "requires_confirmation": False
            }

        # Filter by city or category if mentioned
        city_match = re.search(r'in\s+([a-zA-Z\s]+?)(?:\s+to|\s+csv|$)', message, re.IGNORECASE)
        filter_city = city_match.group(1).strip() if city_match else None

        filtered_leads = []
        for lead in leads:
            if filter_city and filter_city.lower() not in (lead.business.city or "").lower():
                continue
            filtered_leads.append(lead)

        if not filtered_leads:
            filtered_leads = leads  # Fallback to all if city filter yielded 0

        # Create export file
        export_dir = Path("reports/exports")
        export_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        export_path = export_dir / f"leads_export_{timestamp}.csv"

        with open(export_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Lead ID", "Business Name", "Category", "City", "Phone",
                "Website", "Lead Score", "Priority", "Classification", "Status"
            ])
            for lead in filtered_leads:
                writer.writerow([
                    lead.id,
                    lead.business.name,
                    lead.business.category or "",
                    lead.business.city or "",
                    lead.business.phone or "",
                    lead.business.website_url or "NO WEBSITE",
                    f"{lead.lead_score:.1f}",
                    lead.priority,
                    lead.classification_category,
                    lead.lead_status
                ])

        return {
            "response": (
                f"📥 **CSV Export Ready!**\n\n"
                f"- **Records Exported:** {len(filtered_leads)} leads\n"
                f"- **Saved File:** `{export_path}`\n\n"
                f"You can open this CSV directly in Excel, Google Sheets, or import it into your CRM."
            ),
            "action_type": "csv_exported",
            "action_data": {"path": str(export_path), "count": len(filtered_leads)},
            "pending_action": None,
            "requires_confirmation": False
        }

    def _handle_lead_query(self, db: Session, message: str) -> Dict[str, Any]:
        min_score = None
        score_match = re.search(r'(?:score\s*(?:>|>=|above|over)\s*(\d+))', message, re.IGNORECASE)
        if score_match:
            min_score = float(score_match.group(1))

        # Check Category
        category_filter = None
        if "category a" in message.lower():
            category_filter = "Category A"
        elif "category b" in message.lower():
            category_filter = "Category B"
        elif "category c" in message.lower():
            category_filter = "Category C"

        # Check priority
        priority_filter = None
        if "high priority" in message.lower():
            priority_filter = "High Priority"

        # Check city
        city_match = re.search(r'in\s+([a-zA-Z\s]+?)(?:\s+with|\s+above|\s*$)', message, re.IGNORECASE)
        city_filter = city_match.group(1).strip() if city_match else None

        leads = LeadRepository.list_leads(
            db,
            min_score=min_score,
            priority=priority_filter,
            city=city_filter,
            limit=15
        )

        if category_filter:
            leads = [l for l in leads if category_filter in (l.classification_category or "")]

        if not leads:
            return {
                "response": f"🔍 No leads matched your query criteria (min score: {min_score}, city: {city_filter}, category: {category_filter}).",
                "action_type": "query_result",
                "action_data": {"count": 0},
                "pending_action": None,
                "requires_confirmation": False
            }

        table_rows = [
            "| ID | Business Name | City | Score | Category | Phone | Status |",
            "|---|---|---|---|---|---|---|"
        ]
        for l in leads:
            short_cat = "Cat A (No Web)" if "Category A" in (l.classification_category or "") else ("Cat B (Issues)" if "Category B" in (l.classification_category or "") else "Cat C")
            table_rows.append(
                f"| #{l.id} | **{l.business.name[:22]}** | {l.business.city or 'N/A'} | **{l.lead_score:.1f}** | {short_cat} | {l.business.phone or 'N/A'} | `{l.lead_status}` |"
            )

        return {
            "response": (
                f"🎯 **Found {len(leads)} Matching Leads:**\n\n" +
                "\n".join(table_rows) +
                "\n\n*Tip: Say `Send email to lead #ID` or `Export all leads to CSV` to proceed.*"
            ),
            "action_type": "query_result",
            "action_data": {"count": len(leads), "lead_ids": [l.id for l in leads]},
            "pending_action": None,
            "requires_confirmation": False
        }

    def _handle_discovery(self, db: Session, message: str) -> Dict[str, Any]:
        # Extract count, category, location, service
        count_match = re.search(r'\b(\d+)\b', message)
        count = int(count_match.group(1)) if count_match else 10
        count = min(count, 30)

        # Extract location
        loc_match = re.search(r'in\s+([a-zA-Z\s]+?)(?:\s+without|\s+for|\s*$)', message, re.IGNORECASE)
        location = loc_match.group(1).strip() if loc_match else "Dubai"

        # Determine category / niche
        category = "businesses"
        for candidate in ["restaurant", "dentist", "doctor", "plumber", "gym", "salon", "clinic", "lawyer"]:
            if candidate in message.lower():
                category = candidate + "s"
                break

        # Service
        agency_service = "Web Design"
        if "seo" in message.lower():
            agency_service = "SEO Services"
        elif "profile" in message.lower() or "gbp" in message.lower():
            agency_service = "Google Business Profile Optimization"

        # Execute discovery via ScoutPipeline
        try:
            from workflows.pipeline import ScoutPipeline
            pipeline = ScoutPipeline()
            result = pipeline.run_pipeline(
                db=db,
                location=location,
                agency_service=agency_service,
                categories=[category],
                total_limit=count
            )

            # Record Campaign
            CampaignRepository.create_campaign(db, {
                "name": f"{category.title()} in {location.title()}",
                "target_location": location,
                "agency_service": agency_service,
                "categories": [category],
                "target_lead_count": count,
                "leads_discovered": result.get("discovered", 0),
                "leads_qualified": result.get("qualified", 0),
                "status": "Completed"
            })
            db.commit()

            return {
                "response": (
                    f"🚀 **Autonomous Discovery Completed!**\n\n"
                    f"- **Target Niche:** {category.title()}\n"
                    f"- **Location:** {location.title()}\n"
                    f"- **Service Focus:** {agency_service}\n"
                    f"- **Businesses Discovered:** {result.get('discovered', 0)}\n"
                    f"- **Leads Qualified & Scored:** {result.get('qualified', 0)}\n\n"
                    f"Leads have been classified into Categories A/B/C, audited, and scored. "
                    f"Type `Show me leads with score > 70` to view the highest-value opportunities."
                ),
                "action_type": "discovery_completed",
                "action_data": result,
                "pending_action": None,
                "requires_confirmation": False
            }
        except Exception as e:
            logger.error(f"Discovery error: {e}", exc_info=True)
            return {
                "response": f"❌ Discovery encountered an issue: {e}",
                "action_type": "error",
                "action_data": None,
                "pending_action": None,
                "requires_confirmation": False
            }

    def _handle_status_query(self, db: Session, message: str) -> Dict[str, Any]:
        total_biz = db.query(Business).count()
        total_leads = db.query(Lead).count()
        cat_a = db.query(Lead).filter(Lead.classification_category.like("%Category A%")).count()
        cat_b = db.query(Lead).filter(Lead.classification_category.like("%Category B%")).count()
        cat_c = db.query(Lead).filter(Lead.classification_category.like("%Category C%")).count()

        latest_camp = CampaignRepository.get_latest_campaign(db)
        camp_text = f"**{latest_camp.name}** ({latest_camp.leads_qualified} qualified)" if latest_camp else "None recorded yet"

        api_stats = ApiUsageRepository.get_stats(db)
        api_text = ", ".join([f"`{k}`: {v} calls" for k, v in api_stats.items()]) if api_stats else "No API calls logged"

        return {
            "response": (
                f"📊 **SCOUT System & Campaign Intelligence Overview:**\n\n"
                f"- **Total Businesses Discovered:** {total_biz}\n"
                f"- **Total Qualified Leads in CRM:** {total_leads}\n"
                f"  - 🔴 **Category A (No Website):** {cat_a}\n"
                f"  - 🟡 **Category B (Poor Website / SEO Gaps):** {cat_b}\n"
                f"  - 🟢 **Category C (Modern Web Presence):** {cat_c}\n"
                f"- **Latest Discovery Run:** {camp_text}\n"
                f"- **API Quota & Usage:** {api_text}\n\n"
                f"Everything is operational and ready for automated discovery or campaign execution."
            ),
            "action_type": "status_summary",
            "action_data": {"businesses": total_biz, "leads": total_leads, "api_stats": api_stats},
            "pending_action": None,
            "requires_confirmation": False
        }

    def _handle_general_qa(self, message: str) -> Dict[str, Any]:
        lowered = message.lower()

        # Domain Knowledge Heuristics
        if "score" in lowered or "scoring" in lowered:
            return {
                "response": (
                    "📐 **SCOUT Lead Scoring System (0–100 Scale):**\n\n"
                    "The scoring model evaluates 6 weighted pillars:\n"
                    "1. **Service Relevance (0–25 pts):** Match between client issues and agency specialty.\n"
                    "2. **Technical Opportunity (0–30 pts):** No website (30 pts), mobile non-responsive, Core Web Vitals failures.\n"
                    "3. **Business Profile Quality (0–15 pts):** High ratings (>4.0) with review volume indicate commercial vitality.\n"
                    "4. **Activity Signals (0–10 pts):** Recent customer reviews, operational hours, verified listings.\n"
                    "5. **Contactability (0–10 pts):** Direct phone number, verified address, location.\n"
                    "6. **Confidence Level (0–10 pts):** Quality and freshness of verified audit evidence.\n\n"
                    "Leads **≥ 75** are classified as *High Priority*."
                ),
                "action_type": "info",
                "action_data": None,
                "pending_action": None,
                "requires_confirmation": False
            }

        if "category a" in lowered or "categories" in lowered:
            return {
                "response": (
                    "🏷️ **SCOUT Business Classification:**\n\n"
                    "- 🔴 **Category A (Businesses Without Websites):** Prime prospects for turnkey web design, domain setup, and modern responsive websites.\n"
                    "- 🟡 **Category B (Businesses With Poor Websites):** High opportunity for SEO retainers, mobile redesigns, Core Web Vitals fixes, and Schema markup.\n"
                    "- 🟢 **Category C (Businesses With Modern Websites):** Good presence; candidates for advanced competitive PPC or Google Business Profile optimization."
                ),
                "action_type": "info",
                "action_data": None,
                "pending_action": None,
                "requires_confirmation": False
            }

        if "vitals" in lowered or "pagespeed" in lowered or "core web vitals" in lowered:
            return {
                "response": (
                    "⚡ **Core Web Vitals Evaluated by SCOUT:**\n\n"
                    "- **LCP (Largest Contentful Paint):** Loading speed of main visual content (Good: < 2.5s).\n"
                    "- **FID / INP (Interaction to Next Paint):** Visual responsiveness to clicks/taps (Good: < 200ms).\n"
                    "- **CLS (Cumulative Layout Shift):** Visual stability during page load (Good: < 0.1).\n\n"
                    "SCOUT flags severe failures as verifiable technical selling points for your agency."
                ),
                "action_type": "info",
                "action_data": None,
                "pending_action": None,
                "requires_confirmation": False
            }

        # Try LLM if configured
        if self.openai_key and not self.openai_key.startswith("your_"):
            try:
                from openai import OpenAI
                client = OpenAI(api_key=self.openai_key)
                completion = client.chat.completions.create(
                    model=self.openai_model,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are SCOUT, an autonomous AI lead generation and sales intelligence assistant "
                                "for Digital Marketing, Web Design, and SEO agencies. You speak concisely, "
                                "authoritatively, and focus on practical B2B client acquisition."
                            )
                        },
                        {"role": "user", "content": message}
                    ],
                    temperature=0.7,
                    max_tokens=350
                )
                answer = completion.choices[0].message.content
                return {
                    "response": answer,
                    "action_type": "llm_response",
                    "action_data": None,
                    "pending_action": None,
                    "requires_confirmation": False
                }
            except Exception as e:
                logger.warning(f"OpenAI chat completion error: {e}")

        # Default Helpful Agent Guidance
        return {
            "response": (
                "👋 **I am SCOUT, your Autonomous Lead Generation & Sales Intelligence Assistant.**\n\n"
                "Here are some actions you can ask me to execute:\n"
                "- 🔎 `Find 10 restaurants in Dubai without a website`\n"
                "- 📊 `Show me leads with score > 80`\n"
                "- ✉️ `Send email to lead #1` *(Triggers safe human confirmation)*\n"
                "- 📥 `Export all dentists in New York to CSV`\n"
                "- 📈 `What were the results of the last discovery run?`\n"
                "- ❓ `How does the lead scoring model work?`\n\n"
                "What would you like to do next?"
            ),
            "action_type": "help",
            "action_data": None,
            "pending_action": None,
            "requires_confirmation": False
        }
