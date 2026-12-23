"""
Website Crawler & Probing Tool
Implements SSRF protection, HTTP probing, redirect detection, and HTML parsing
for website verification and technical audits.
"""
from typing import Dict, Any, Optional
import time
import socket
import ipaddress
import urllib.parse
import re
import requests
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)

# Private and loopback IP ranges to block against SSRF
PRIVATE_NETWORKS = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]


def is_safe_url(url: str) -> bool:
    """
    Validates URL to protect against SSRF and local network access.
    """
    if not url:
        return False
    try:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        
        hostname = parsed.hostname
        if not hostname or hostname in ("localhost", "127.0.0.1", "::1"):
            return False

        # Resolve IP and verify it's not private
        try:
            ip_str = socket.gethostbyname(hostname)
            ip_obj = ipaddress.ip_address(ip_str)
            for net in PRIVATE_NETWORKS:
                if ip_obj in net:
                    return False
        except socket.gaierror:
            # Cannot resolve DNS
            return True  # Will fail gracefully during request
        return True
    except Exception:
        return False


class WebsiteCrawler:
    """Safe website probe and lightweight HTML auditor."""

    def __init__(self, timeout: int = 8):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 SCOUT/1.0"
        })

    def probe_url(self, url: str) -> Dict[str, Any]:
        """
        Probes a website to determine reachability, redirects, SSL validity, and response time.
        """
        if not url:
            return {
                "reachable": False,
                "error": "EMPTY_URL",
                "status_code": None
            }

        if not url.startswith(("http://", "https://")):
            url = f"https://{url}"

        if not is_safe_url(url):
            return {
                "reachable": False,
                "error": "SSRF_PROTECTED_OR_INVALID_URL",
                "status_code": None
            }

        start_time = time.time()
        try:
            resp = self.session.get(url, timeout=self.timeout, allow_redirects=True, verify=True)
            elapsed_ms = round((time.time() - start_time) * 1000, 2)
            
            return {
                "reachable": resp.status_code < 400,
                "status_code": resp.status_code,
                "final_url": str(resp.url),
                "is_redirected": str(resp.url) != url,
                "ssl_valid": resp.url.startswith("https://"),
                "response_time_ms": elapsed_ms,
                "content_type": resp.headers.get("Content-Type", ""),
                "error": None
            }
        except requests.exceptions.SSLError as e:
            elapsed_ms = round((time.time() - start_time) * 1000, 2)
            # Try HTTP if HTTPS failed with SSL error
            http_url = url.replace("https://", "http://", 1)
            try:
                resp = self.session.get(http_url, timeout=self.timeout, allow_redirects=True)
                return {
                    "reachable": resp.status_code < 400,
                    "status_code": resp.status_code,
                    "final_url": str(resp.url),
                    "is_redirected": True,
                    "ssl_valid": False,
                    "response_time_ms": elapsed_ms,
                    "error": "SSL_CERT_ERROR_FALLBACK_HTTP"
                }
            except Exception:
                return {
                    "reachable": False,
                    "status_code": None,
                    "ssl_valid": False,
                    "response_time_ms": elapsed_ms,
                    "error": f"SSL_ERROR: {str(e)}"
                }
        except requests.exceptions.Timeout:
            return {
                "reachable": False,
                "status_code": None,
                "error": "CONNECTION_TIMEOUT"
            }
        except requests.exceptions.ConnectionError:
            return {
                "reachable": False,
                "status_code": None,
                "error": "DNS_OR_CONNECTION_FAILED"
            }
        except Exception as e:
            return {
                "reachable": False,
                "status_code": None,
                "error": str(e)
            }

    def inspect_html(self, url: str) -> Dict[str, Any]:
        """
        Fetches and audits page HTML for technical SEO, mobile viewport, and conversion cues.
        """
        if not url.startswith(("http://", "https://")):
            url = f"https://{url}"

        if not is_safe_url(url):
            return {"error": "SSRF_PROTECTED_URL"}

        try:
            resp = self.session.get(url, timeout=self.timeout, allow_redirects=True)
            if resp.status_code >= 400:
                return {
                    "error": f"HTTP_{resp.status_code}",
                    "status_code": resp.status_code
                }

            html = resp.text
            soup = BeautifulSoup(html, "html.parser")

            # Page Title
            title_tag = soup.find("title")
            meta_title = title_tag.get_text().strip() if title_tag else None

            # Meta Description
            desc_tag = soup.find("meta", attrs={"name": "description"}) or soup.find("meta", attrs={"property": "og:description"})
            meta_desc = desc_tag.get("content", "").strip() if desc_tag else None

            # Headings
            h1_tags = soup.find_all("h1")
            h1_content = h1_tags[0].get_text().strip() if h1_tags else None

            # Viewport
            viewport = soup.find("meta", attrs={"name": "viewport"})
            has_viewport = bool(viewport and "width=device-width" in viewport.get("content", ""))

            # Images & Alt
            images = soup.find_all("img")
            total_images = len(images)
            missing_alt = sum(1 for img in images if not img.get("alt") or not img.get("alt").strip())

            # Conversion features
            has_form = len(soup.find_all("form")) > 0
            has_phone_cta = bool(soup.find("a", href=lambda h: h and h.startswith("tel:")))
            has_booking_cta = bool(soup.find(lambda el: el.name in ("a", "button") and any(w in el.get_text().lower() for w in ["book", "appointment", "reserve", "schedule"])))
            
            # Social links
            social_domains = ["facebook.com", "instagram.com", "twitter.com", "linkedin.com", "tiktok.com"]
            has_social = bool(soup.find("a", href=lambda h: h and any(dom in h.lower() for dom in social_domains)))

            # Canonical URL
            canonical = soup.find("link", rel="canonical")
            canonical_url = canonical.get("href") if canonical else None

            # OpenGraph Tags
            og_title = soup.find("meta", property="og:title")
            og_desc = soup.find("meta", property="og:description")
            has_opengraph = bool(og_title or og_desc)

            # Structured Data (Schema.org / JSON-LD)
            json_ld_tags = soup.find_all("script", attrs={"type": "application/ld+json"})
            has_schema = len(json_ld_tags) > 0

            # Subheadings H2
            h2_tags = soup.find_all("h2")

            # Check robots.txt and sitemap.xml
            robots_sitemap = self.check_robots_and_sitemap(resp.url)

            # Extract public business contact email if present (mailto: or visible text)
            extracted_email = None
            ignore_email_parts = ("example.com", "sentry.io", "wixpress.com", "schema.org", ".png", ".jpg", ".jpeg", ".webp", ".svg")
            for a_tag in soup.find_all("a", href=True):
                href_val = a_tag["href"].strip()
                if href_val.lower().startswith("mailto:"):
                    cand = href_val[7:].split("?")[0].strip()
                    if "@" in cand and not any(bad in cand.lower() for bad in ignore_email_parts):
                        extracted_email = cand
                        break
            if not extracted_email:
                page_text = soup.get_text(" ", strip=True)
                for match in re.findall(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", page_text):
                    if not any(bad in match.lower() for bad in ignore_email_parts):
                        extracted_email = match
                        break

            return {
                "status_code": resp.status_code,
                "final_url": str(resp.url),
                "has_ssl": resp.url.startswith("https://"),
                "has_meta_title": bool(meta_title and len(meta_title) >= 10),
                "meta_title": meta_title,
                "has_meta_description": bool(meta_desc and len(meta_desc) >= 30),
                "meta_description": meta_desc,
                "has_h1": len(h1_tags) > 0,
                "h1_content": h1_content,
                "h1_count": len(h1_tags),
                "h2_count": len(h2_tags),
                "has_viewport": has_viewport,
                "mobile_friendly": has_viewport,
                "images_count": total_images,
                "images_missing_alt": missing_alt,
                "has_contact_form": has_form,
                "has_phone_cta": has_phone_cta,
                "has_booking_cta": has_booking_cta,
                "has_social_links": has_social,
                "canonical_url": canonical_url,
                "has_opengraph": has_opengraph,
                "has_schema_markup": has_schema,
                "has_robots_txt": robots_sitemap.get("has_robots_txt", False),
                "has_sitemap": robots_sitemap.get("has_sitemap", False),
                "extracted_email": extracted_email
            }

        except Exception as e:
            return {"error": str(e)}

    def check_robots_and_sitemap(self, base_url: str) -> Dict[str, bool]:
        """
        Safely probes whether robots.txt and sitemap.xml exist on the domain.
        """
        result = {"has_robots_txt": False, "has_sitemap": False}
        try:
            parsed = urllib.parse.urlparse(base_url)
            root_url = f"{parsed.scheme}://{parsed.netloc}"

            if not is_safe_url(root_url):
                return result

            # Probe robots.txt (fast lightweight HEAD or GET)
            try:
                r_resp = self.session.get(f"{root_url}/robots.txt", timeout=4)
                if r_resp.status_code == 200 and "user-agent" in r_resp.text.lower():
                    result["has_robots_txt"] = True
            except Exception:
                pass

            # Probe sitemap.xml
            try:
                s_resp = self.session.get(f"{root_url}/sitemap.xml", timeout=4)
                if s_resp.status_code == 200 and ("<urlset" in s_resp.text or "<sitemapindex" in s_resp.text):
                    result["has_sitemap"] = True
            except Exception:
                pass

        except Exception:
            pass

        return result
