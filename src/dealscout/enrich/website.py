from __future__ import annotations

import re
from urllib.parse import urlparse


URL_REGEX = re.compile(r"https?://[\\w.-]+(?:\\.[a-z]{2,})(?:/[^\\s]*)?", re.IGNORECASE)
DOMAIN_REGEX = re.compile(r"\\b[\\w.-]+\\.[a-z]{2,}\\b", re.IGNORECASE)


def extract_website(text: str, source_url: str, company_name: str) -> str | None:
    publisher_domain = urlparse(source_url).netloc
    company_lower = company_name.lower()

    for match in URL_REGEX.findall(text):
        domain = urlparse(match).netloc
        if not domain or domain == publisher_domain:
            continue
        if company_lower and company_lower.replace(" ", "") in domain.replace("-", ""):
            return match

    for match in DOMAIN_REGEX.findall(text):
        if match == publisher_domain:
            continue
        if company_lower and company_lower.replace(" ", "") in match.replace("-", ""):
            return f"https://{match}"

    return None
