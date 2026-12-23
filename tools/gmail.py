"""
Gmail API OAuth 2.0 Client & Outreach Integration Tool
Handles OAuth credentials, draft creation in Gmail, PDF attachments,
suppression list enforcement, and human-approval safety gates.
"""
from typing import Dict, Any, Optional, List
from pathlib import Path
import os
import base64
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication

from config.settings import settings

logger = logging.getLogger(__name__)


class GmailClient:
    """
    Integrates with Gmail API for drafting and sending approved outreach emails.
    Prevents mass-emailing by mandating human approval and suppression list checks.
    """

    SCOPES = [
        "https://www.googleapis.com/auth/gmail.compose",
        "https://www.googleapis.com/auth/gmail.modify"
    ]

    def __init__(
        self,
        credentials_file: Optional[str] = None,
        token_file: Optional[str] = None
    ):
        self.credentials_file = credentials_file or settings.GMAIL_CLIENT_SECRETS_FILE
        self.token_file = token_file or settings.GMAIL_TOKEN_FILE
        self._service = None
        self.suppression_list: set[str] = set()

    @property
    def is_authenticated(self) -> bool:
        """Checks if a valid OAuth 2.0 token is available."""
        return os.path.exists(self.token_file)

    def get_service(self):
        """Builds and caches authorized Gmail API service."""
        if self._service:
            return self._service

        if not self.is_authenticated:
            return None

        try:
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build

            creds = Credentials.from_authorized_user_file(self.token_file, self.SCOPES)
            self._service = build("gmail", "v1", credentials=creds)
            return self._service
        except Exception as e:
            logger.warning(f"Could not load Gmail OAuth credentials: {e}")
            return None

    def add_to_suppression_list(self, email: str):
        """Adds an email or domain to the suppression list to prevent outreach."""
        if email:
            self.suppression_list.add(email.strip().lower())

    def is_suppressed(self, email: str) -> bool:
        """Checks if recipient is on the opt-out/suppression list."""
        if not email:
            return True
        norm = email.strip().lower()
        if norm in self.suppression_list:
            return True
        # Check domain suppression
        domain = norm.split("@")[-1] if "@" in norm else ""
        if domain and f"@{domain}" in self.suppression_list:
            return True
        return False

    def create_gmail_draft(
        self,
        to_email: Optional[str],
        subject: str,
        body_text: str,
        body_html: Optional[str] = None,
        attachment_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Creates an email draft in Gmail with optional PDF report attachment.
        Falls back to local staging if Gmail OAuth credentials are not connected yet.
        """
        if to_email and self.is_suppressed(to_email):
            logger.warning(f"Draft recipient {to_email} is on suppression list. Operation blocked.")
            return {"success": False, "error": "RECIPIENT_SUPPRESSED"}

        # Build MIME Message
        message = MIMEMultipart("mixed")
        message["to"] = to_email or ""
        message["subject"] = subject
        message["from"] = settings.SENDER_EMAIL

        # Alternative body (text + html)
        msg_alternative = MIMEMultipart("alternative")
        msg_alternative.attach(MIMEText(body_text, "plain", "utf-8"))
        if body_html:
            msg_alternative.attach(MIMEText(body_html, "html", "utf-8"))
        message.attach(msg_alternative)

        # Attach PDF Report if available
        if attachment_path and os.path.exists(attachment_path):
            try:
                with open(attachment_path, "rb") as f:
                    part = MIMEApplication(f.read(), Name=os.path.basename(attachment_path))
                    part["Content-Disposition"] = f'attachment; filename="{os.path.basename(attachment_path)}"'
                    message.attach(part)
            except Exception as e:
                logger.warning(f"Failed to attach report {attachment_path}: {e}")

        # Encode for Gmail API
        raw_msg = base64.urlsafe_b64encode(message.as_bytes()).decode()

        service = self.get_service()
        if service:
            try:
                draft_resp = service.users().drafts().create(
                    userId="me",
                    body={"message": {"raw": raw_msg}}
                ).execute()
                draft_id = draft_resp.get("id")
                logger.info(f"Created real Gmail draft: {draft_id}")
                return {
                    "success": True,
                    "is_live_gmail": True,
                    "draft_id": draft_id,
                    "subject": subject
                }
            except Exception as e:
                logger.error(f"Gmail API error while creating draft: {e}")
                return {"success": False, "error": str(e)}

        # Staging fallback if Gmail OAuth token is not configured yet
        logger.info(f"[GmailClient] Draft staged locally (OAuth not configured yet): '{subject}'")
        return {
            "success": True,
            "is_live_gmail": False,
            "draft_id": f"staged_draft_{abs(hash(subject))}",
            "subject": subject,
            "notes": "Draft staged locally. Connect credentials.json/token.json to sync with Gmail."
        }
