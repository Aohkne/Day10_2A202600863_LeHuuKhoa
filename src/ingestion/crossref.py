from __future__ import annotations

import re
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import requests

from core.config import Settings
from core.utils import normalize_whitespace, write_json


@dataclass(frozen=True)
class PaperRecord:
    paper_id: str
    title: str
    summary: str
    authors: list[str]
    categories: list[str]
    primary_category: str
    published: str
    updated: str
    abs_url: str
    pdf_url: str
    comment: str


def _strip_jats(text: str) -> str:
    """Remove JATS XML tags from abstract."""
    return re.sub(r"<[^>]+>", " ", text or "")


def _parse_date_parts(date_obj: dict | None) -> str:
    if not date_obj:
        return ""
    parts = date_obj.get("date-parts", [[]])
    if not parts or not parts[0]:
        return ""
    dp = parts[0]
    if len(dp) >= 3:
        return f"{dp[0]:04d}-{dp[1]:02d}-{dp[2]:02d}"
    if len(dp) == 2:
        return f"{dp[0]:04d}-{dp[1]:02d}-01"
    if len(dp) == 1:
        return f"{dp[0]:04d}-01-01"
    return ""


def parse_crossref_payload(payload: dict) -> list[PaperRecord]:
    """Parse Crossref payload into list of PaperRecord."""
    items = payload.get("message", {}).get("items", [])
    records: list[PaperRecord] = []
    for item in items:
        doi = item.get("DOI", "").strip()
        if not doi:
            continue

        # Title
        raw_titles = item.get("title", [])
        title = normalize_whitespace(raw_titles[0]) if raw_titles else ""
        if not title:
            continue

        # Abstract
        raw_abstract = item.get("abstract", "") or ""
        summary = normalize_whitespace(_strip_jats(raw_abstract))

        # Authors
        authors: list[str] = []
        for auth in item.get("author", []):
            given = auth.get("given", "").strip()
            family = auth.get("family", "").strip()
            name = f"{given} {family}".strip()
            if name:
                authors.append(name)

        # Categories / subjects
        categories: list[str] = [s.strip() for s in item.get("subject", []) if s.strip()]
        primary_category = categories[0] if categories else ""

        # Dates
        published = _parse_date_parts(item.get("published") or item.get("published-print") or item.get("published-online"))
        updated = _parse_date_parts(item.get("created"))

        # URLs
        abs_url = item.get("URL", f"https://doi.org/{doi}")
        pdf_url = ""
        for link in item.get("link", []):
            if "pdf" in link.get("content-type", "").lower() or "pdf" in link.get("URL", "").lower():
                pdf_url = link.get("URL", "")
                break

        comment = item.get("note", "") or ""

        records.append(
            PaperRecord(
                paper_id=doi,
                title=title,
                summary=summary,
                authors=authors,
                categories=categories,
                primary_category=primary_category,
                published=published,
                updated=updated,
                abs_url=abs_url,
                pdf_url=pdf_url,
                comment=normalize_whitespace(comment),
            )
        )
    return records


def fetch_source_records(settings: Settings) -> list[PaperRecord]:
    """Call Crossref API, save raw response, parse into records."""
    base_url = "https://api.crossref.org/works"
    # Only use from-pub-date filter since has-abstract is not a valid Crossref filter
    source_filter = ",".join(
        part for part in settings.source_filter.split(",") if "has-abstract" not in part
    )
    params: dict = {
        "query": settings.source_query,
        "rows": settings.max_results,
        "mailto": "student@example.com",
        "sort": "relevance",
    }
    if source_filter:
        params["filter"] = source_filter

    max_retries = 5
    backoff = 2.0
    response = None
    for attempt in range(max_retries):
        try:
            response = requests.get(base_url, params=params, timeout=30)
            if response.status_code in {429, 503}:
                time.sleep(backoff * (attempt + 1))
                continue
            response.raise_for_status()
            break
        except requests.RequestException:
            if attempt == max_retries - 1:
                raise
            time.sleep(backoff * (attempt + 1))

    payload = response.json()

    # Save raw API response
    settings.paths.raw_api_response.parent.mkdir(parents=True, exist_ok=True)
    write_json(settings.paths.raw_api_response, payload)

    records = parse_crossref_payload(payload)

    # Save parsed records as JSON
    write_json(
        settings.paths.raw_records_json,
        [asdict(r) for r in records],
    )

    return records


def load_raw_records(path: Path) -> list[PaperRecord]:
    """Load JSON snapshot and map to PaperRecord."""
    import json
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [
        PaperRecord(
            paper_id=item["paper_id"],
            title=item["title"],
            summary=item["summary"],
            authors=item["authors"],
            categories=item["categories"],
            primary_category=item["primary_category"],
            published=item["published"],
            updated=item["updated"],
            abs_url=item["abs_url"],
            pdf_url=item["pdf_url"],
            comment=item["comment"],
        )
        for item in raw
    ]
