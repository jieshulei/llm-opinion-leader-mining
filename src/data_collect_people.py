"""
Create and maintain the public-figure seed list.

Input:
    None by default. A future version may read a manually curated file.

Output:
    data/people.csv with public-figure metadata.

This file intentionally contains only a lightweight scaffold. Replace the seed
data with a verified research sample before using it in the final project.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_PATH = PROJECT_ROOT / "data" / "people.csv"


@dataclass
class PublicPerson:
    """A single public figure in the research sample."""

    person_id: str
    name: str
    category: str
    country: str
    public_profile_url: str
    notes: str


def build_seed_people() -> list[PublicPerson]:
    """
    Build a small starter list of public figures.

    Returns:
        A list of PublicPerson records. These examples are placeholders and
        should be verified and expanded before formal analysis.
    """

    return [
        PublicPerson(
            person_id="person_001",
            name="Alexandria Ocasio-Cortez",
            category="us_public_official",
            country="United States",
            public_profile_url="",
            notes="TODO: Add verified official profile and platform handles.",
        ),
        PublicPerson(
            person_id="person_002",
            name="Bernie Sanders",
            category="us_public_official",
            country="United States",
            public_profile_url="",
            notes="TODO: Add verified official profile and platform handles.",
        ),
        PublicPerson(
            person_id="person_003",
            name="Ted Cruz",
            category="us_public_official",
            country="United States",
            public_profile_url="",
            notes="TODO: Add verified official profile and platform handles.",
        ),
    ]


def people_to_dataframe(people: Iterable[PublicPerson]) -> pd.DataFrame:
    """
    Convert public-figure records into a DataFrame.

    Args:
        people: Iterable of PublicPerson records.

    Returns:
        DataFrame with one row per public figure.
    """

    return pd.DataFrame([asdict(person) for person in people])


def save_people(df: pd.DataFrame, output_path: Path = DEFAULT_OUTPUT_PATH) -> Path:
    """
    Save the public-figure list to CSV.

    Args:
        df: DataFrame produced by people_to_dataframe.
        output_path: Target CSV path.

    Returns:
        The path that was written.
    """

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    return output_path


def parse_args() -> argparse.Namespace:
    """Parse command-line options for the seed-list generator."""

    parser = argparse.ArgumentParser(description="Create the public-figure seed list.")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Output CSV path. Default: data/people.csv",
    )
    return parser.parse_args()


def main() -> None:
    """Generate the starter people file."""

    args = parse_args()
    people = build_seed_people()
    df = people_to_dataframe(people)
    written_path = save_people(df, args.output)
    print(f"Saved {len(df)} people to {written_path}")


if __name__ == "__main__":
    main()
