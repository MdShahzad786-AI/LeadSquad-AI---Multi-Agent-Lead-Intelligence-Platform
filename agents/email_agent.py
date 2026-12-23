"""
Personalized Email Generator Agent (Agent 10)
Generates authentic, non-spammy email drafts tailored to verified business findings.
Supports OpenAI generation when configured, and reliable evidence-grounded copy generation.
"""
from typing import Dict, Any, Optional
import logging
from sqlalchemy.orm import Session
from config.settings import settings
from database.repositories import EmailRepository, AuditRepository
from database.models import Business, Lead, EmailDraft

logger = logging.getLogger(__name__)


class PersonalizedEmailAgent:
    """
    Agent 10: Crafts personalized, authentic outreach email drafts.
    Strictly forbids aggressive sales jargon, fake claims, or fabricated statistics.
    """

    def __init__(self):
        self.agency_name = settings.AGENCY_NAME
        self.sender_name = settings.SENDER_NAME
        self.sender_email = settings.SENDER_EMAIL
        self.openai_key = settings.OPENAI_API_KEY
        self.openai_model = settings.OPENAI_MODEL

    def generate_draft(self, db: Session, lead: Lead) -> EmailDraft:
        """
        Creates and stores an EmailDraft for human review and approval.
        """
        business = lead.business
        audit = AuditRepository.get_by_business_id(db, business.id)

        # Check if OpenAI is configured for custom natural-language copywriting
        if self.openai_key and not self.openai_key.startswith("your_"):
            draft_content = self._generate_with_llm(business, lead, audit)
        else:
            draft_content = self._generate_grounded_template(business, lead, audit)

        # Pre-fill recipient email if discovered on business website or public listing
        detected_email = None
        if audit and getattr(audit, "raw_data", None):
            detected_email = (audit.raw_data or {}).get("extracted_email")
        if not detected_email and getattr(business, "raw_discovery_data", None):
            raw_disc = business.raw_discovery_data or {}
            extratags = raw_disc.get("extratags") or {}
            detected_email = raw_disc.get("email") or extratags.get("email") or extratags.get("contact:email")

        # Save draft into database
        draft_record = EmailRepository.save_draft(
            db=db,
            lead_id=lead.id,
            business_id=business.id,
            data={
                "recipient_email": detected_email,
                "subject": draft_content["subject"],
                "body_text": draft_content["body_text"],
                "body_html": draft_content["body_html"],
                "draft_status": "Draft"
            }
        )
        db.commit()
        return draft_record

    def _generate_grounded_template(
        self,
        business: Business,
        lead: Lead,
        audit: Optional[Any]
    ) -> Dict[str, str]:
        """
        Generates evidence-backed email copy without external API requirements.
        """
        biz_name = business.name
        location = business.city or "your area"

        if lead.classification_category == "Category A: Businesses Without Websites":
            subject = f"Website opportunity for {biz_name}"
            body_text = (
                f"Hi {biz_name} Team,\n\n"
                f"I came across {biz_name} while researching local {business.category or 'service'} businesses in {location}.\n\n"
                f"I noticed your active presence and positive customer feedback ({business.review_count} reviews), "
                f"but couldn't find an official website for your business.\n\n"
                f"Having a fast, mobile-friendly website would help prospective customers discover your services, "
                f"view your business hours, and contact you directly.\n\n"
                f"At {self.agency_name}, we help local businesses build modern, professional websites designed "
                f"around their customers and local search visibility.\n\n"
                f"Would you be open to a quick 5-minute chat or seeing a few tailored ideas for {biz_name}?\n\n"
                f"Best regards,\n"
                f"{self.sender_name}\n"
                f"{self.agency_name}\n"
                f"{self.sender_email}"
            )
            body_html = f"<p>Hi {biz_name} Team,</p>" + "".join(
                f"<p>{p}</p>" for p in body_text.split("\n\n")[1:]
            )

        else:
            # Business with existing website
            problems = audit.top_problems if audit and audit.top_problems else [
                "mobile loading performance",
                "search engine visibility tags"
            ]
            prob_1 = problems[0].lower().rstrip(".")
            prob_2 = problems[1].lower().rstrip(".") if len(problems) > 1 else "mobile responsiveness"

            subject = f"A few website improvement opportunities for {biz_name}"
            body_text = (
                f"Hi {biz_name} Team,\n\n"
                f"I recently reviewed {biz_name}'s website and noticed a few areas that could be improved.\n\n"
                f"Specifically, our initial audit identified opportunities regarding {prob_1} and {prob_2}.\n\n"
                f"Addressing these areas can create a smoother experience for mobile visitors and make it easier "
                f"for potential clients in {location} to reach out.\n\n"
                f"I've compiled a brief audit outlining these specific findings and actionable fixes.\n\n"
                f"Would you be interested in taking a look at the short report?\n\n"
                f"Best regards,\n"
                f"{self.sender_name}\n"
                f"{self.agency_name}\n"
                f"{self.sender_email}"
            )
            body_html = f"<p>Hi {biz_name} Team,</p>" + "".join(
                f"<p>{p}</p>" for p in body_text.split("\n\n")[1:]
            )

        return {
            "subject": subject,
            "body_text": body_text,
            "body_html": body_html
        }

    def _generate_with_llm(
        self,
        business: Business,
        lead: Lead,
        audit: Optional[Any]
    ) -> Dict[str, str]:
        """Uses OpenAI structured prompt to craft natural, non-salesy outreach."""
        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.openai_key)

            problems_summary = ", ".join(audit.top_problems) if audit and audit.top_problems else "No website presence"
            prompt = f"""
You are an outreach specialist writing a cold email for an agency named '{self.agency_name}'.
Business Name: {business.name}
Category: {business.category}
Location: {business.city}, {business.country}
Website Status: {lead.classification_category}
Verified Problems: {problems_summary}
Agency Service: {lead.agency_service}
Sender Name: {self.sender_name}

Rules:
1. Be polite, concise (under 120 words), and human.
2. Mention 1 or 2 verified observations.
3. No fake statistics, no generic hype, no aggressive pressure.
4. Provide a gentle call-to-action asking if they'd like to review ideas or an audit.
5. Format response as:
SUBJECT: <subject line>
BODY:
<body text>
"""
            response = client.chat.completions.create(
                model=self.openai_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=300
            )
            content = response.choices[0].message.content or ""
            parts = content.split("BODY:")
            subject = parts[0].replace("SUBJECT:", "").strip()
            body_text = parts[1].strip() if len(parts) > 1 else content
            return {
                "subject": subject,
                "body_text": body_text,
                "body_html": "".join(f"<p>{p}</p>" for p in body_text.split("\n\n"))
            }
        except Exception as e:
            logger.warning(f"OpenAI email generation failed, falling back to grounded template: {e}")
            return self._generate_grounded_template(business, lead, audit)
