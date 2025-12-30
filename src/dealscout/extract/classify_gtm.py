from __future__ import annotations

from dealscout.models import CompanyProfile, DealEvent


def _company_type(text: str) -> str:
    lowered = text.lower()
    if "b2b" in lowered or "saas" in lowered or "enterprise" in lowered:
        return "B2B SaaS"
    if "fintech" in lowered:
        return "Fintech"
    if "marketplace" in lowered:
        return "Marketplace"
    if "ai" in lowered or "artificial intelligence" in lowered:
        return "AI"
    return "Other"


def _customer_type(text: str) -> str:
    lowered = text.lower()
    if "enterprise" in lowered:
        return "Enterprise"
    if "mid-market" in lowered:
        return "Mid-Market"
    if "smb" in lowered or "small business" in lowered:
        return "SMB"
    return "Mixed"


def _gtm_motion(text: str) -> str:
    lowered = text.lower()
    if "plg" in lowered or "product-led" in lowered:
        return "PLG"
    if "sales-led" in lowered or "enterprise sales" in lowered:
        return "Sales-led"
    return "Unknown"


def _hiring_likelihood(round_type: str | None) -> str:
    if not round_type:
        return "Low"
    rt = round_type.lower()
    if "series a" in rt or "series b" in rt:
        return "High"
    if "seed" in rt:
        return "Medium"
    return "Medium"


def classify_company(event: DealEvent, text: str, *, website: str | None = None, product_summary: str | None = None) -> CompanyProfile:
    company_type = _company_type(text)
    customer_type = _customer_type(text)
    gtm_motion = _gtm_motion(text)

    return CompanyProfile(
        company_name=event.company_name,
        website=website or event.company_website,
        hq_country=None,
        employee_size_band=None,
        company_type=company_type,
        customer_type=customer_type,
        gtm_motion=gtm_motion,
        product_summary=product_summary,
    )


def classify_hiring(round_type: str | None) -> str:
    return _hiring_likelihood(round_type)
