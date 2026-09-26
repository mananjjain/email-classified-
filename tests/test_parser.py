"""
Unit tests for Gmail reader MIME decoding and HTML cleanup.
"""

import base64
from app.gmail.reader import (
    decode_base64_payload,
    clean_html_content,
    extract_email_body_from_payload,
    parse_header_values,
)


def test_decode_base64():
    original = "Hello, this is a test message with special characters: 🚀 & €."
    encoded = base64.urlsafe_b64encode(original.encode("utf-8")).decode("utf-8")
    assert decode_base64_payload(encoded) == original


def test_clean_html_content():
    raw_html = """
    <html>
        <head><title>Ignore Title</title><style>.banner{color:red;}</style></head>
        <body>
            <script>console.log("tracking");</script>
            <h2>Amazon Order Confirmation</h2>
            <p>Your package is out for delivery today!</p>
            <a href="https://example.com/track">Track Package</a>
        </body>
    </html>
    """
    cleaned = clean_html_content(raw_html)
    assert "Amazon Order Confirmation" in cleaned
    assert "out for delivery today!" in cleaned
    assert "console.log" not in cleaned
    assert ".banner" not in cleaned


def test_parse_header_values():
    headers = [
        {"name": "From", "value": "hr@meta.com"},
        {"name": "Subject", "value": "Offer Letter - AI Engineer"},
        {"name": "Date", "value": "27 Sep 2026 12:00:00 +0000"},
        {"name": "To", "value": "candidate@example.com"}
    ]
    parsed = parse_header_values(headers)
    assert parsed["sender"] == "hr@meta.com"
    assert parsed["subject"] == "Offer Letter - AI Engineer"
    assert parsed["date"] == "27 Sep 2026 12:00:00 +0000"


def test_extract_multipart_payload():
    plain_text = "Your internship interview has been scheduled."
    plain_encoded = base64.urlsafe_b64encode(plain_text.encode("utf-8")).decode("utf-8")
    
    html_text = "<p>Your <b>internship</b> interview has been scheduled.</p>"
    html_encoded = base64.urlsafe_b64encode(html_text.encode("utf-8")).decode("utf-8")

    payload = {
        "mimeType": "multipart/alternative",
        "parts": [
            {
                "mimeType": "text/plain",
                "body": {"data": plain_encoded}
            },
            {
                "mimeType": "text/html",
                "body": {"data": html_encoded}
            }
        ]
    }

    body = extract_email_body_from_payload(payload)
    assert plain_text in body
