"""
Gmail Reader module.
Extracts, parses, and cleans messages retrieved from Gmail API.
"""

import base64
import re
from typing import Any, Optional
from bs4 import BeautifulSoup
from googleapiclient.discovery import Resource


def decode_base64_payload(data_str: str) -> str:
    """Safely decodes standard and URL-safe base64 strings."""
    if not data_str:
        return ""
    try:
        # Standardize URL-safe base64 characters
        padded = data_str.replace("-", "+").replace("_", "/")
        # Add padding if necessary
        remainder = len(padded) % 4
        if remainder:
            padded += "=" * (4 - remainder)
        decoded_bytes = base64.b64decode(padded)
        return decoded_bytes.decode("utf-8", errors="replace")
    except Exception:
        return ""


def clean_html_content(html_str: str) -> str:
    """
    Cleans raw HTML email content into clean, readable text.
    Strips script, style, head, comments, and collapses excess whitespace.
    """
    if not html_str:
        return ""
    try:
        soup = BeautifulSoup(html_str, "html.parser")
        
        # Remove unwanted tags
        for element in soup(["script", "style", "head", "title", "meta", "noscript"]):
            element.decompose()

        # Get text with space separators
        text = soup.get_text(separator=" ")
        
        # Clean extra whitespace and blank lines
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        cleaned = " ".join(" ".join(lines).split())
        return cleaned
    except Exception:
        # Fallback regex tag stripping
        cleaned = re.sub(r"<[^>]+>", " ", html_str)
        return " ".join(cleaned.split())


def extract_email_body_from_payload(payload: dict[str, Any]) -> str:
    """
    Recursively navigates MIME message payload parts.
    Prefers text/plain; falls back to text/html if plain text is absent.
    """
    if not payload:
        return ""

    plain_parts: list[str] = []
    html_parts: list[str] = []

    def _walk_parts(part: dict[str, Any]):
        mime_type = part.get("mimeType", "")
        body_obj = part.get("body", {})
        data = body_obj.get("data", "")

        if data:
            decoded = decode_base64_payload(data)
            if mime_type == "text/plain":
                plain_parts.append(decoded)
            elif mime_type == "text/html":
                html_parts.append(decoded)

        # Recurse into multipart children
        for sub_part in part.get("parts", []):
            _walk_parts(sub_part)

    _walk_parts(payload)

    if plain_parts:
        # Normalize whitespace in plain text
        raw_text = "\n".join(plain_parts)
        # Collapse multiple empty lines
        lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
        return "\n".join(lines)
    elif html_parts:
        combined_html = "\n".join(html_parts)
        return clean_html_content(combined_html)
    
    return ""


def parse_header_values(headers: list[dict[str, str]]) -> dict[str, str]:
    """Extracts standard email headers (From, Subject, Date, To) from Gmail headers list."""
    header_map: dict[str, str] = {
        "sender": "Unknown Sender",
        "subject": "(No Subject)",
        "date": "Unknown Date",
        "to": ""
    }
    
    for h in headers:
        name = h.get("name", "").lower()
        value = h.get("value", "")
        if name == "from":
            header_map["sender"] = value
        elif name == "subject":
            header_map["subject"] = value
        elif name == "date":
            header_map["date"] = value
        elif name == "to":
            header_map["to"] = value

    return header_map


def fetch_and_clean_email(service: Resource, message_id: str) -> Optional[dict[str, str]]:
    """
    Fetches full message details by ID and parses it into a clean structured dictionary.
    """
    try:
        msg = service.users().messages().get(
            userId="me",
            id=message_id,
            format="full"
        ).execute()

        payload = msg.get("payload", {})
        headers = payload.get("headers", [])
        parsed_headers = parse_header_values(headers)
        
        raw_body = extract_email_body_from_payload(payload)
        
        # If body is still empty, check snippet
        if not raw_body or not raw_body.strip():
            raw_body = msg.get("snippet", "")

        # Truncate extremely huge emails cleanly to avoid blowing LLM context (e.g. 4000 chars)
        clean_body = raw_body.strip()
        if len(clean_body) > 4000:
            clean_body = clean_body[:4000] + "... [Content Truncated for Analysis]"

        return {
            "id": msg.get("id", message_id),
            "thread_id": msg.get("threadId", ""),
            "sender": parsed_headers["sender"],
            "subject": parsed_headers["subject"],
            "date": parsed_headers["date"],
            "body": clean_body
        }
    except Exception as exc:
        # Return None or raise to let caller handle
        return None


def get_recent_emails(
    service: Resource,
    max_results: int = 50,
    query: Optional[str] = None
) -> list[dict[str, str]]:
    """
    Retrieves a list of recent email messages from Gmail (userId='me').
    Filters messages and extracts structured content.
    """
    try:
        response = service.users().messages().list(
            userId="me",
            maxResults=max_results,
            q=query
        ).execute()

        messages_meta = response.get("messages", [])
        if not messages_meta:
            return []

        results: list[dict[str, str]] = []
        for meta in messages_meta:
            msg_id = meta.get("id")
            if not msg_id:
                continue
            email_data = fetch_and_clean_email(service, msg_id)
            if email_data:
                results.append(email_data)

        return results
    except Exception as exc:
        raise RuntimeError(f"Failed to fetch emails from Gmail: {exc}") from exc
