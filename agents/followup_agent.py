"""
Follow-up Management Agent (Agent 16)
Schedules follow-up dates, drafts non-repetitive sequential follow-ups,
and enforces strict safety gates (stops on reply, unsubscribe, or negative response).
"""
from typing import Dict, Any, Optional
from datetime import datetime, timedelta, timezone
import logging
from sqlalchemy.orm import Session
from database.models import Business, Lead, EmailDraft
from database.repositories import EmailRepository, LeadRepository
from config.settings import settings

logger = logging.getLogger(__name__)


class FollowUpAgent:
    """
    Manages intelligent follow-up sequences.
    Ensures zero spam: max 2 follow-ups, stops immediately upon reply or opt-out.
    """

    TERMINAL_STATUSES = {
        "Replied", "Interested", "Meeting Scheduled", "Won", "Lost", "Not Interested", "Unsubscribed"
    }

    def __init__(self):
        self.agency_name = settings.AGENCY_NAME
        self.sender_name = settings.SENDER_NAME

    def should_follow_up(self, lead: Lead) -> bool:
        """Determines if a lead is eligible for a follow-up."""
        if lead.lead_status in self.TERMINAL_STATUSES:
            return False
        if not lead.email_drafts:
            return False

        draft = lead.email_drafts[0]
        # Maximum 2 follow-ups
        if (draft.follow_up_count or 0) >= 2:
            return False

        return True

    def schedule_next_follow_up(
        self,
        db: Session,
        lead: Lead,
        days_delay: int = 4
    ) -> Optional[datetime]:
        """
        Calculates suggested follow-up date and stores in draft record.
        """
        if not self.should_follow_up(lead):
            return None

        draft = lead.email_drafts[0]
        suggested_date = datetime.now(timezone.utc) + timedelta(days=days_delay)
        draft.follow_up_suggested_date = suggested_date
        db.commit()
        return suggested_date

    def generate_followup_message(
        self,
        db: Session,
        lead: Lead
    ) -> Optional[EmailDraft]:
        """
        Drafts a distinct, contextual follow-up email.
        """
        if not self.should_follow_up(lead):
            logger.info(f"Lead {lead.id} ({lead.business.name}) is not eligible for follow-up.")
            return None

        business = lead.business
        draft = lead.email_drafts[0]
        step = (draft.follow_up_count or 0) + 1

        biz_name = business.name
        is_no_web = "Without Websites" in (lead.classification_category or "")

        if step == 1:
            subject = f"Quick follow-up regarding {biz_name}'s online presence"
            if is_no_web:
                body_text = (
                    f"Hi {biz_name} Team,\n\n"
                    f"Following up on my note from last week regarding an official website for {biz_name}.\n\n"
                    f"Given your active local customer base ({business.review_count} Google reviews), "
                    f"we put together a quick wireframe showing how an online reservation & service menu page "
                    f"could help capture visitors searching for {business.category or 'services'} in {business.city or 'your city'}.\n\n"
                    f"Happy to send over the link if you'd like to take a look!\n\n"
                    f"Best regards,\n"
                    f"{self.sender_name}\n"
                    f"{self.agency_name}"
                )
            else:
                body_text = (
                    f"Hi {biz_name} Team,\n\n"
                    f"I wanted to quickly follow up on the website audit I prepared for {biz_name}.\n\n"
                    f"Just wanted to check if you had a chance to review the speed & search visibility observations.\n\n"
                    f"If you'd like me to send over the short 1-page summary PDF, just let me know!\n\n"
                    f"Best regards,\n"
                    f"{self.sender_name}\n"
                    f"{self.agency_name}"
                )
        else:
            # Final polite touchpoint (Step 2)
            subject = f"Closing the loop regarding {biz_name}"
            body_text = (
                f"Hi {biz_name} Team,\n\n"
                f"I realize you're likely busy managing operations at {biz_name}.\n\n"
                f"I won't follow up further, but if you ever decide to look into "
                f"{'building an official website' if is_no_web else 'upgrading your website speed and local search ranking'}, "
                f"feel free to reach out anytime.\n\n"
                f"Wishing you and the team continued success!\n\n"
                f"Best regards,\n"
                f"{self.sender_name}\n"
                f"{self.agency_name}"
            )

        # Update draft record
        draft.subject = subject
        draft.body_text = body_text
        draft.body_html = "".join(f"<p>{p}</p>" for p in body_text.split("\n\n"))
        draft.follow_up_count = step
        draft.follow_up_suggested_date = datetime.now(timezone.utc) + timedelta(days=5)
        draft.draft_status = "Draft"  # Requires user approval before sending
        db.commit()

        logger.info(f"Generated follow-up step {step} for {biz_name}")
        return draft
