"""
Collect public text posts for selected public figures.

Input:
    data/people.csv

Output:
    data/raw_posts.csv

The current version is a scaffold. It defines the expected function boundaries
and output schema, but does not call real social-media APIs yet.
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PEOPLE_PATH = PROJECT_ROOT / "data" / "people.csv"
DEFAULT_OUTPUT_PATH = PROJECT_ROOT / "data" / "raw_posts.csv"

POST_COLUMNS = [
    "post_id",
    "person_id",
    "person_name",
    "source_platform",
    "published_at",
    "text",
    "url",
    "like_count",
    "share_count",
    "comment_count",
]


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


def collect_posts_for_person(
    person: dict[str, Any],
    source_platform: str,
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """
    Collect public posts for one person.

    Args:
        person: One row from the people table as a dictionary.
        source_platform: Data source name, such as x, facebook, official_site,
            press_release, or dataset.
        start_date: Optional inclusive start date.
        end_date: Optional inclusive end date.
        limit: Maximum number of posts to collect for this person.

    Returns:
        A list of post dictionaries matching POST_COLUMNS.

    TODO:
        - Add real API or scraping logic for legal public sources.
        - Add authentication, rate-limit handling, pagination, and retries.
        - Store raw API responses separately if reproducibility is required.
    """

    _ = (person, source_platform, start_date, end_date, limit)
    return []


def collect_all_posts(
    people_df: pd.DataFrame,
    source_platform: str = "official_or_public_source",
    limit_per_person: int = 100,
) -> pd.DataFrame:
    """
    Collect posts for every person in the sample.

    Args:
        people_df: Public-figure metadata.
        source_platform: Name of the selected public source.
        limit_per_person: Maximum posts per person.

    Returns:
        DataFrame using POST_COLUMNS.
    """

    records: list[dict[str, Any]] = []
    for _, row in people_df.iterrows():
        records.extend(
            collect_posts_for_person(
                person=row.to_dict(),
                source_platform=source_platform,
                limit=limit_per_person,
            )
        )

    return pd.DataFrame(records, columns=POST_COLUMNS)


def save_posts(df: pd.DataFrame, output_path: Path = DEFAULT_OUTPUT_PATH) -> Path:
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


def parse_args() -> argparse.Namespace:
    """Parse command-line options for data collection."""

    parser = argparse.ArgumentParser(description="Collect public text posts.")
    parser.add_argument("--people", type=Path, default=DEFAULT_PEOPLE_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--source", type=str, default="official_or_public_source")
    parser.add_argument("--limit-per-person", type=int, default=100)
    return parser.parse_args()


def main() -> None:
    """Run the placeholder post-collection pipeline."""

    args = parse_args()
    people_df = load_people(args.people)
    posts_df = collect_all_posts(
        people_df=people_df,
        source_platform=args.source,
        limit_per_person=args.limit_per_person,
    )
    written_path = save_posts(posts_df, args.output)
    print(f"Saved {len(posts_df)} raw posts to {written_path}")


if __name__ == "__main__":
    main()
