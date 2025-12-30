import re

SUFFIXES = ["inc", "ltd", "limited", "gmbh", "corp", "corporation", "llc"]


def normalize_company_name(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", "", name.lower())
    parts = [part for part in cleaned.split() if part and part not in SUFFIXES]
    return " ".join(parts)


def normalize_investor_name(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", "", name.lower())
    return " ".join(cleaned.split())
