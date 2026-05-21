"""Collect public text data for selected public figures.

Input:
    data/people.csv
    optional .env with X_BEARER_TOKEN

Output:
    data/raw_posts.csv
    data/clean_posts.csv
    outputs/data_collection_summary.md

RSS and official news pages are the primary source. X API collection is optional
and is skipped when no local Bearer Token is configured or when the API returns
permission, payment, authentication, or rate-limit errors.
"""

from __future__ import annotations

import argparse
import email.utils
import html
import os
import re
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, time as datetime_time, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

from data_clean import (
    DEFAULT_MIN_TEXT_LENGTH,
    DEFAULT_OUTPUT_PATH as DEFAULT_CLEAN_OUTPUT_PATH,
    clean_posts,
    save_clean_posts,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PEOPLE_PATH = PROJECT_ROOT / "data" / "people.csv"
DEFAULT_RAW_OUTPUT_PATH = PROJECT_ROOT / "data" / "raw_posts.csv"
DEFAULT_SUMMARY_OUTPUT_PATH = PROJECT_ROOT / "outputs" / "data_collection_summary.md"
X_API_BASE_URL = "https://api.x.com/2"
DEFAULT_TIMEOUT_SECONDS = 30
DEFAULT_LIMIT_PER_PERSON = 25
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) academic research project"
OPTIONAL_X_ERROR_CODES = {401, 402, 403, 429}
TOKEN_PLACEHOLDERS = {"", "replace_with_your_x_bearer_token", "your_new_x_bearer_token"}

RAW_COLUMNS = [
    "record_id",
    "person_id",
    "name",
    "party",
    "state",
    "chamber",
    "platform",
    "source_type",
    "created_at",
    "title",
    "text",
    "url",
    "rss_url",
    "public_profile_url",
    "x_username",
    "x_user_id",
    "lang",
    "like_count",
    "share_count",
    "comment_count",
    "quote_count",
]


@dataclass
class CollectionReport:
    """Warnings and per-person collection state for summary output."""

    warnings: list[str] = field(default_factory=list)
    failed_people: list[str] = field(default_factory=list)
    x_skipped_reason: str = ""


class OptionalXApiError(RuntimeError):
    """A recoverable X API error."""

    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        super().__init__(message)


def clean_cell(value: Any) -> str:
    """
    Convert a CSV cell into a safe string.

    Args:
        value: Raw cell value from pandas.

    Returns:
        Empty string for missing values, otherwise a stripped string.
    """

    if value is None or pd.isna(value):
        return ""
    return str(value).strip()


def split_urls(value: Any) -> list[str]:
    """
    Split a semicolon, pipe, comma, or newline separated URL cell.

    Args:
        value: Raw CSV cell value.

    Returns:
        List of URL strings.
    """

    raw = clean_cell(value)
    if not raw:
        return []
    return [part.strip() for part in re.split(r"[;|\n,]+", raw) if part.strip()]


def load_people(people_path: Path = DEFAULT_PEOPLE_PATH) -> pd.DataFrame:
    """
    Load the public-figure list.

    Args:
        people_path: Path to data/people.csv.

    Returns:
        DataFrame containing public-figure metadata.
    """

    if not people_path.exists():
        raise FileNotFoundError(
            f"People file not found: {people_path}. Run data_collect_people.py first."
        )
    return pd.read_csv(people_path)


def get_optional_bearer_token(env_var: str = "X_BEARER_TOKEN") -> str | None:
    """
    Load the optional X API Bearer Token from environment variables or .env.

    Args:
        env_var: Environment variable name.

    Returns:
        Bearer Token string, or None when unavailable.
    """

    env_path = PROJECT_ROOT / ".env"
    if env_path.exists():
        load_dotenv(env_path)

    token = os.getenv(env_var, "").strip()
    if token.lower() in TOKEN_PLACEHOLDERS:
        print("X_BEARER_TOKEN is not configured. Skipping optional X API collection.")
        return None

    return token


def parse_optional_date(value: str | None, *, end_of_day: bool = False) -> str | None:
    """
    Convert YYYY-MM-DD input into an X API ISO 8601 timestamp.

    Args:
        value: Date string from the command line.
        end_of_day: Whether to convert to 23:59:59 UTC.

    Returns:
        RFC3339 timestamp string, or None.
    """

    if not value:
        return None

    parsed_date = datetime.strptime(value, "%Y-%m-%d").date()
    parsed_time = datetime_time.max if end_of_day else datetime_time.min
    parsed_datetime = datetime.combine(parsed_date, parsed_time, tzinfo=timezone.utc)
    return parsed_datetime.isoformat().replace("+00:00", "Z")


def normalize_created_at(value: str) -> str:
    """
    Normalize RSS or HTTP date strings when possible.

    Args:
        value: Raw date string.

    Returns:
        ISO date/time string or the original string.
    """

    value = clean_cell(value)
    if not value:
        return ""

    try:
        parsed = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return value

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def strip_html_text(raw_html: str) -> str:
    """
    Convert small HTML fragments into readable text.

    Args:
        raw_html: HTML content or plain text.

    Returns:
        Cleaned readable text.
    """

    if not raw_html:
        return ""
    soup = BeautifulSoup(html.unescape(raw_html), "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "svg", "form"]):
        tag.decompose()
    text = soup.get_text(" ", strip=True)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_article_text(raw_html: str) -> str:
    """
    Extract article-like text from an official web page.

    Args:
        raw_html: Full HTML document.

    Returns:
        Extracted text. Empty string when no useful text is found.
    """

    soup = BeautifulSoup(raw_html, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "svg", "form", "aside"]):
        tag.decompose()

    selectors = [
        "article",
        "main",
        ".entry-content",
        ".post-content",
        ".field--name-body",
        ".press-release-body",
        ".body-copy",
    ]
    candidates = []
    for selector in selectors:
        candidates.extend(soup.select(selector))

    if not candidates:
        candidates = soup.find_all(["p", "h1", "h2", "h3"])

    text_blocks = [
        candidate.get_text(" ", strip=True)
        for candidate in candidates
        if candidate.get_text(" ", strip=True)
    ]
    text = " ".join(text_blocks)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def fetch_text(
    session: requests.Session,
    url: str,
    *,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    attempts: int = 3,
) -> tuple[int, str]:
    """
    Fetch URL text using a normal browser-like user agent.

    Args:
        session: Reusable requests session.
        url: Target URL.
        timeout: Request timeout in seconds.
        attempts: Maximum request attempts.

    Returns:
        HTTP status code and response text.
    """

    last_error: requests.RequestException | None = None
    for attempt in range(1, attempts + 1):
        try:
            response = session.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=timeout,
            )
            return response.status_code, response.text
        except requests.RequestException as exc:
            last_error = exc
            if attempt < attempts:
                time.sleep(attempt)

    if last_error:
        raise last_error
    raise RuntimeError(f"Failed to fetch URL: {url}")



def text_from_xml_child(item: ET.Element, names: list[str]) -> str:
    """Get text from the first matching XML child name."""

    for child in list(item):
        short_name = child.tag.split("}", 1)[-1].lower()
        if short_name in names and child.text:
            return child.text.strip()
    return ""


def parse_rss_items(xml_text: str) -> list[dict[str, str]]:
    """
    Parse RSS or Atom XML items.

    Args:
        xml_text: RSS/Atom XML text.

    Returns:
        List of item dictionaries.
    """

    root = ET.fromstring(xml_text)
    items: list[dict[str, str]] = []

    rss_items = root.findall(".//item")
    if rss_items:
        for item in rss_items:
            items.append(
                {
                    "title": text_from_xml_child(item, ["title"]),
                    "url": text_from_xml_child(item, ["link"]),
                    "created_at": normalize_created_at(
                        text_from_xml_child(item, ["pubdate", "published", "updated"])
                    ),
                    "text": strip_html_text(
                        text_from_xml_child(item, ["encoded", "description", "summary"])
                    ),
                }
            )
        return items

    for entry in root.findall(".//{http://www.w3.org/2005/Atom}entry"):
        link = ""
        for child in list(entry):
            short_name = child.tag.split("}", 1)[-1].lower()
            if short_name == "link":
                link = child.attrib.get("href", "")
                break
        items.append(
            {
                "title": text_from_xml_child(entry, ["title"]),
                "url": link,
                "created_at": normalize_created_at(
                    text_from_xml_child(entry, ["published", "updated"])
                ),
                "text": strip_html_text(
                    text_from_xml_child(entry, ["content", "summary"])
                ),
            }
        )
    return items


def base_record(person: dict[str, Any]) -> dict[str, Any]:
    """Build person metadata shared by every raw record."""

    return {
        "person_id": clean_cell(person.get("person_id")),
        "name": clean_cell(person.get("name")),
        "party": clean_cell(person.get("party")),
        "state": clean_cell(person.get("state")),
        "chamber": clean_cell(person.get("chamber")),
        "rss_url": clean_cell(person.get("rss_url")),
        "public_profile_url": clean_cell(person.get("public_profile_url")),
        "x_username": clean_cell(person.get("x_username")).lstrip("@"),
        "x_user_id": clean_cell(person.get("x_user_id")),
    }


def make_record(
    person: dict[str, Any],
    *,
    platform: str,
    source_type: str,
    created_at: str,
    title: str,
    text: str,
    url: str,
    record_id: str,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a raw record using the shared schema."""

    record = base_record(person)
    record.update(
        {
            "record_id": record_id,
            "platform": platform,
            "source_type": source_type,
            "created_at": created_at,
            "title": title,
            "text": text,
            "url": url,
            "lang": "",
            "like_count": "",
            "share_count": "",
            "comment_count": "",
            "quote_count": "",
        }
    )
    if extra:
        record.update(extra)
    return record


def collect_rss_for_person(
    session: requests.Session,
    person: dict[str, Any],
    *,
    limit: int,
    report: CollectionReport,
) -> list[dict[str, Any]]:
    """
    Collect records from one person's RSS feed.

    Args:
        session: Reusable requests session.
        person: One person row as a dictionary.
        limit: Maximum records to keep.
        report: Mutable warning report.

    Returns:
        Raw records collected from RSS.
    """

    rss_urls = split_urls(person.get("rss_url"))
    name = clean_cell(person.get("name"))
    if not rss_urls:
        return []

    rss_items: list[dict[str, str]] = []
    active_rss_url = ""
    for rss_url in rss_urls:
        try:
            status_code, xml_text = fetch_text(session, rss_url)
            if status_code >= 400:
                warning = f"RSS warning for {name}: HTTP {status_code} at {rss_url}"
                print(warning)
                report.warnings.append(warning)
                continue
            rss_items = parse_rss_items(xml_text)
            active_rss_url = rss_url
            break
        except (requests.RequestException, ET.ParseError, ValueError) as exc:
            warning = f"RSS warning for {name}: {exc} at {rss_url}"
            print(warning)
            report.warnings.append(warning)

    if not rss_items:
        return []

    records: list[dict[str, Any]] = []
    for index, item in enumerate(rss_items[:limit], start=1):
        url = item.get("url", "")
        text = item.get("text", "")
        if url and len(text) < 280:
            try:
                detail_status, detail_html = fetch_text(session, url)
                if detail_status < 400:
                    detail_text = extract_article_text(detail_html)
                    if len(detail_text) > len(text):
                        text = detail_text
            except requests.RequestException as exc:
                warning = f"Detail page warning for {name}: {url} ({exc})"
                print(warning)
                report.warnings.append(warning)

        records.append(
            make_record(
                person,
                platform="rss",
                source_type="rss",
                created_at=item.get("created_at", ""),
                title=item.get("title", ""),
                text=text,
                url=url,
                record_id=f"{clean_cell(person.get('person_id'))}_rss_{index}",
                extra={"rss_url": active_rss_url},
            )
        )

    return records


class LinkCollector:
    """Collect official press links from a page with BeautifulSoup."""

    PRESS_PATTERNS = [
        "press-release",
        "press-releases",
        "newsroom",
        "news-releases",
        "media/press",
    ]

    @classmethod
    def is_candidate(cls, href: str, text: str) -> bool:
        href_l = href.lower()
        text_l = text.lower()
        parsed = urlparse(href)
        normalized_path = parsed.path.rstrip("/").lower()
        if len(text.strip()) < 12:
            return False
        if parsed.fragment:
            return False
        if text_l in {"press releases", "newsroom", "skip to content"}:
            return False
        if normalized_path.endswith(("/newsroom/press-releases", "/media/press-releases")):
            return False
        if any(word in text_l for word in ["privacy", "newsletter", "facebook", "instagram"]):
            return False
        return any(pattern in href_l for pattern in cls.PRESS_PATTERNS)


def collect_official_page_for_person(
    session: requests.Session,
    person: dict[str, Any],
    *,
    limit: int,
    report: CollectionReport,
) -> list[dict[str, Any]]:
    """
    Collect records from a public official news or press page.

    Args:
        session: Reusable requests session.
        person: One person row as a dictionary.
        limit: Maximum records to keep.
        report: Mutable warning report.

    Returns:
        Raw records collected from official web pages.
    """

    official_url = clean_cell(person.get("public_profile_url"))
    name = clean_cell(person.get("name"))
    if not official_url:
        return []

    try:
        status_code, page_html = fetch_text(session, official_url)
    except requests.RequestException as exc:
        warning = f"Official page warning for {name}: {exc}"
        print(warning)
        report.warnings.append(warning)
        return []

    if status_code >= 400:
        warning = f"Official page warning for {name}: HTTP {status_code} at {official_url}"
        print(warning)
        report.warnings.append(warning)
        return []

    soup = BeautifulSoup(page_html, "html.parser")
    seen: set[str] = set()
    links: list[tuple[str, str]] = []
    normalized_official_url = official_url.rstrip("/").lower()
    for anchor in soup.find_all("a", href=True):
        href = urljoin(official_url, anchor["href"])
        title = anchor.get_text(" ", strip=True)
        if href.rstrip("/").lower() == normalized_official_url:
            continue
        if href in seen or not LinkCollector.is_candidate(href, title):
            continue
        seen.add(href)
        links.append((href, title))
        if len(links) >= limit:
            break

    records: list[dict[str, Any]] = []
    for index, (url, title) in enumerate(links, start=1):
        try:
            detail_status, detail_html = fetch_text(session, url)
            if detail_status >= 400:
                warning = f"Official detail warning for {name}: HTTP {detail_status} at {url}"
                print(warning)
                report.warnings.append(warning)
                continue
            text = extract_article_text(detail_html)
        except requests.RequestException as exc:
            warning = f"Official detail warning for {name}: {url} ({exc})"
            print(warning)
            report.warnings.append(warning)
            continue

        records.append(
            make_record(
                person,
                platform="official_site",
                source_type="official_page",
                created_at="",
                title=title,
                text=text,
                url=url,
                record_id=f"{clean_cell(person.get('person_id'))}_official_{index}",
            )
        )

    return records


def request_x_api(
    session: requests.Session,
    endpoint: str,
    bearer_token: str,
    params: dict[str, Any] | None = None,
    *,
    wait_on_rate_limit: bool = False,
) -> dict[str, Any]:
    """
    Make one GET request to the optional X API.

    Raises OptionalXApiError for authentication, permission, payment, and
    rate-limit responses so the caller can continue with RSS/official sources.
    """

    url = f"{X_API_BASE_URL}{endpoint}"
    headers = {"Authorization": f"Bearer {bearer_token}"}
    response = session.get(
        url,
        headers=headers,
        params=params,
        timeout=DEFAULT_TIMEOUT_SECONDS,
    )

    if response.status_code == 429 and wait_on_rate_limit:
        reset_at = int(response.headers.get("x-rate-limit-reset", "0") or "0")
        wait_seconds = max(0, min(reset_at - int(time.time()), 900))
        if wait_seconds:
            print(f"X API rate limit reached. Waiting {wait_seconds} seconds...")
            time.sleep(wait_seconds)
            response = session.get(
                url,
                headers=headers,
                params=params,
                timeout=DEFAULT_TIMEOUT_SECONDS,
            )

    if response.status_code in OPTIONAL_X_ERROR_CODES:
        raise OptionalXApiError(
            response.status_code,
            f"X API returned HTTP {response.status_code}; skipping optional X API collection.",
        )

    try:
        response.raise_for_status()
    except requests.HTTPError as exc:
        detail = response.text[:300].replace("\n", " ")
        raise requests.HTTPError(
            f"X API request failed: HTTP {response.status_code}. "
            f"Endpoint: {endpoint}. Response: {detail}"
        ) from exc

    return response.json()


def lookup_x_user(
    session: requests.Session,
    username: str,
    bearer_token: str,
    *,
    wait_on_rate_limit: bool,
) -> dict[str, Any]:
    """Look up an X user by username."""

    payload = request_x_api(
        session=session,
        endpoint=f"/users/by/username/{username}",
        bearer_token=bearer_token,
        params={"user.fields": "created_at,description,verified,public_metrics,url"},
        wait_on_rate_limit=wait_on_rate_limit,
    )
    return payload["data"]


def collect_x_for_person(
    session: requests.Session,
    person: dict[str, Any],
    *,
    limit: int,
    bearer_token: str,
    start_date: str | None,
    end_date: str | None,
    exclude_replies: bool,
    exclude_retweets: bool,
    wait_on_rate_limit: bool,
) -> list[dict[str, Any]]:
    """
    Collect optional X API posts for one person.

    Args:
        session: Reusable requests session.
        person: One person row as a dictionary.
        limit: Maximum records to keep.
        bearer_token: X API Bearer Token.
        start_date: Optional X API start timestamp.
        end_date: Optional X API end timestamp.
        exclude_replies: Whether to exclude replies.
        exclude_retweets: Whether to exclude reposts.
        wait_on_rate_limit: Whether to wait once on HTTP 429.

    Returns:
        Raw records collected from X API.
    """

    username = clean_cell(person.get("x_username")).lstrip("@")
    if not username:
        return []

    user_id = clean_cell(person.get("x_user_id"))
    if not user_id:
        user = lookup_x_user(
            session,
            username,
            bearer_token,
            wait_on_rate_limit=wait_on_rate_limit,
        )
        user_id = str(user["id"])

    exclude_values: list[str] = []
    if exclude_replies:
        exclude_values.append("replies")
    if exclude_retweets:
        exclude_values.append("retweets")

    params: dict[str, Any] = {
        "max_results": min(max(limit, 5), 100),
        "tweet.fields": "created_at,public_metrics,lang,source,conversation_id",
    }
    if exclude_values:
        params["exclude"] = ",".join(exclude_values)
    if start_date:
        params["start_time"] = start_date
    if end_date:
        params["end_time"] = end_date

    records: list[dict[str, Any]] = []
    next_token: str | None = None
    while len(records) < limit:
        request_params = params.copy()
        request_params["max_results"] = min(max(limit - len(records), 5), 100)
        if next_token:
            request_params["pagination_token"] = next_token

        payload = request_x_api(
            session=session,
            endpoint=f"/users/{user_id}/tweets",
            bearer_token=bearer_token,
            params=request_params,
            wait_on_rate_limit=wait_on_rate_limit,
        )

        for index, post in enumerate(payload.get("data", []), start=len(records) + 1):
            metrics = post.get("public_metrics", {}) or {}
            post_id = str(post.get("id", ""))
            records.append(
                make_record(
                    person,
                    platform="x_api",
                    source_type="x_api",
                    created_at=post.get("created_at", ""),
                    title="",
                    text=post.get("text", ""),
                    url=f"https://x.com/{username}/status/{post_id}",
                    record_id=f"{clean_cell(person.get('person_id'))}_x_{index}",
                    extra={
                        "x_user_id": user_id,
                        "lang": post.get("lang", ""),
                        "like_count": metrics.get("like_count", ""),
                        "share_count": metrics.get("retweet_count", ""),
                        "comment_count": metrics.get("reply_count", ""),
                        "quote_count": metrics.get("quote_count", ""),
                    },
                )
            )
            if len(records) >= limit:
                break

        next_token = payload.get("meta", {}).get("next_token")
        if not next_token:
            break

    return records


def collect_records(
    people_df: pd.DataFrame,
    *,
    limit_per_person: int = DEFAULT_LIMIT_PER_PERSON,
    start_date: str | None = None,
    end_date: str | None = None,
    use_x: bool = True,
    exclude_replies: bool = True,
    exclude_retweets: bool = True,
    wait_on_rate_limit: bool = False,
) -> tuple[pd.DataFrame, CollectionReport]:
    """
    Collect RSS/official records and optionally fill remaining quota with X API.

    Returns:
        Raw records DataFrame and collection report.
    """

    report = CollectionReport()
    records: list[dict[str, Any]] = []
    bearer_token = get_optional_bearer_token() if use_x else None
    if use_x and not bearer_token:
        report.x_skipped_reason = "X_BEARER_TOKEN missing or placeholder; X API skipped."

    x_available = bool(bearer_token)
    with requests.Session() as session:
        for _, row in people_df.iterrows():
            person = row.to_dict()
            name = clean_cell(person.get("name"))
            print(f"Collecting public text for {name} ...")

            person_records: list[dict[str, Any]] = []
            rss_records = collect_rss_for_person(
                session,
                person,
                limit=limit_per_person,
                report=report,
            )
            person_records.extend(rss_records)

            if len(person_records) < limit_per_person:
                existing_urls = {clean_cell(record.get("url")) for record in person_records}
                official_records = collect_official_page_for_person(
                    session,
                    person,
                    limit=limit_per_person - len(person_records),
                    report=report,
                )
                person_records.extend(
                    record
                    for record in official_records
                    if clean_cell(record.get("url")) not in existing_urls
                )

            if x_available and len(person_records) < limit_per_person and bearer_token:
                try:
                    existing_urls = {clean_cell(record.get("url")) for record in person_records}
                    x_records = collect_x_for_person(
                        session,
                        person,
                        limit=limit_per_person - len(person_records),
                        bearer_token=bearer_token,
                        start_date=start_date,
                        end_date=end_date,
                        exclude_replies=exclude_replies,
                        exclude_retweets=exclude_retweets,
                        wait_on_rate_limit=wait_on_rate_limit,
                    )
                    person_records.extend(
                        record
                        for record in x_records
                        if clean_cell(record.get("url")) not in existing_urls
                    )
                except OptionalXApiError as exc:
                    warning = f"X API warning for {name}: HTTP {exc.status_code}. {exc}"
                    print(warning)
                    report.warnings.append(warning)
                    x_available = False
                    report.x_skipped_reason = f"X API disabled after HTTP {exc.status_code}."
                except (requests.RequestException, KeyError, ValueError) as exc:
                    warning = f"X API warning for {name}: {exc}"
                    print(warning)
                    report.warnings.append(warning)

            if not person_records:
                report.failed_people.append(name)

            records.extend(person_records[:limit_per_person])

    raw_df = pd.DataFrame(records, columns=RAW_COLUMNS)
    return raw_df, report


def save_posts(df: pd.DataFrame, output_path: Path = DEFAULT_RAW_OUTPUT_PATH) -> Path:
    """
    Save collected posts to CSV.

    Args:
        df: Raw posts table.
        output_path: Target CSV path.

    Returns:
        The path that was written.
    """

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    return output_path


def markdown_count_table(counts: pd.Series, key_name: str) -> str:
    """Convert value counts into a compact Markdown table."""

    if counts.empty:
        return "| " + key_name + " | count |\n|---|---|\n"
    lines = ["| " + key_name + " | count |", "|---|---|"]
    for key, value in counts.items():
        lines.append(f"| {key if key else 'unknown'} | {value} |")
    return "\n".join(lines) + "\n"


def build_summary_markdown(
    people_df: pd.DataFrame,
    raw_df: pd.DataFrame,
    clean_df: pd.DataFrame,
    report: CollectionReport,
) -> str:
    """
    Build the data collection summary report.

    Args:
        people_df: People table.
        raw_df: Raw collected text table.
        clean_df: Cleaned text table.
        report: Collection report with warnings and failures.

    Returns:
        Markdown content.
    """

    generated_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    platform_counts = clean_df["platform"].fillna("unknown").value_counts()
    party_counts = clean_df["party"].fillna("unknown").value_counts()
    failed_people = report.failed_people or ["None"]
    warnings = report.warnings or ["None"]

    return f"""# Data Collection Summary

Generated at: {generated_at}

## Counts

- People count: {len(people_df)}
- Raw text count: {len(raw_df)}
- Clean text count: {len(clean_df)}

## Text Count By Platform

{markdown_count_table(platform_counts, "platform")}

## Text Count By Party

{markdown_count_table(party_counts, "party")}

## Failed People

{chr(10).join(f"- {name}" for name in failed_people)}

## Warnings

{chr(10).join(f"- {warning}" for warning in warnings)}

## X API Status

- {report.x_skipped_reason or "X API was available or not needed for this run."}
"""


def save_summary(markdown: str, output_path: Path = DEFAULT_SUMMARY_OUTPUT_PATH) -> Path:
    """Save the data collection summary report."""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    return output_path


def run_collection_pipeline(
    *,
    people_path: Path = DEFAULT_PEOPLE_PATH,
    raw_output_path: Path = DEFAULT_RAW_OUTPUT_PATH,
    clean_output_path: Path = DEFAULT_CLEAN_OUTPUT_PATH,
    summary_output_path: Path = DEFAULT_SUMMARY_OUTPUT_PATH,
    limit_per_person: int = DEFAULT_LIMIT_PER_PERSON,
    start_date: str | None = None,
    end_date: str | None = None,
    use_x: bool = True,
    exclude_replies: bool = True,
    exclude_retweets: bool = True,
    wait_on_rate_limit: bool = False,
    min_text_length: int = DEFAULT_MIN_TEXT_LENGTH,
) -> tuple[pd.DataFrame, pd.DataFrame, Path, Path, Path]:
    """
    Run data collection, cleaning, and summary generation.

    Returns:
        Raw DataFrame, clean DataFrame, and output paths.
    """

    people_df = load_people(people_path)
    start_time = parse_optional_date(start_date)
    end_time = parse_optional_date(end_date, end_of_day=True)
    raw_df, report = collect_records(
        people_df,
        limit_per_person=limit_per_person,
        start_date=start_time,
        end_date=end_time,
        use_x=use_x,
        exclude_replies=exclude_replies,
        exclude_retweets=exclude_retweets,
        wait_on_rate_limit=wait_on_rate_limit,
    )
    raw_path = save_posts(raw_df, raw_output_path)
    clean_df = clean_posts(raw_df, min_text_length=min_text_length)
    clean_path = save_clean_posts(clean_df, clean_output_path)
    summary_md = build_summary_markdown(people_df, raw_df, clean_df, report)
    summary_path = save_summary(summary_md, summary_output_path)
    return raw_df, clean_df, raw_path, clean_path, summary_path


def parse_args() -> argparse.Namespace:
    """Parse command-line options for data collection."""

    parser = argparse.ArgumentParser(description="Collect public text data.")
    parser.add_argument("--people", type=Path, default=DEFAULT_PEOPLE_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_RAW_OUTPUT_PATH)
    parser.add_argument("--clean-output", type=Path, default=DEFAULT_CLEAN_OUTPUT_PATH)
    parser.add_argument("--summary-output", type=Path, default=DEFAULT_SUMMARY_OUTPUT_PATH)
    parser.add_argument("--limit-per-person", type=int, default=DEFAULT_LIMIT_PER_PERSON)
    parser.add_argument("--start-date", type=str, default=None, help="YYYY-MM-DD")
    parser.add_argument("--end-date", type=str, default=None, help="YYYY-MM-DD")
    parser.add_argument("--rss-only", action="store_true", help="Disable optional X API.")
    parser.add_argument(
        "--include-replies",
        action="store_true",
        help="Include X replies. By default replies are excluded.",
    )
    parser.add_argument(
        "--include-retweets",
        action="store_true",
        help="Include X retweets. By default retweets are excluded.",
    )
    parser.add_argument(
        "--wait-on-rate-limit",
        action="store_true",
        help="Wait and retry once when X returns a rate-limit response.",
    )
    parser.add_argument("--min-text-length", type=int, default=DEFAULT_MIN_TEXT_LENGTH)
    return parser.parse_args()


def main() -> None:
    """Run the data collection and cleaning pipeline."""

    args = parse_args()
    raw_df, clean_df, raw_path, clean_path, summary_path = run_collection_pipeline(
        people_path=args.people,
        raw_output_path=args.output,
        clean_output_path=args.clean_output,
        summary_output_path=args.summary_output,
        limit_per_person=args.limit_per_person,
        start_date=args.start_date,
        end_date=args.end_date,
        use_x=not args.rss_only,
        exclude_replies=not args.include_replies,
        exclude_retweets=not args.include_retweets,
        wait_on_rate_limit=args.wait_on_rate_limit,
        min_text_length=args.min_text_length,
    )
    print(f"Saved {len(raw_df)} raw records to {raw_path}")
    print(f"Saved {len(clean_df)} clean records to {clean_path}")
    print(f"Saved data collection summary to {summary_path}")


if __name__ == "__main__":
    main()
