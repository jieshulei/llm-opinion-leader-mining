"""Create and maintain the public-figure seed list.

Input:
    None by default. A future version may read a manually curated file.

Output:
    data/people.csv with public-figure metadata.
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
    role: str
    party: str
    state: str
    chamber: str
    x_username: str
    x_user_id: str
    rss_url: str
    public_profile_url: str
    notes: str


def build_seed_people() -> list[PublicPerson]:
    """
    Build a small starter list of public figures.

    Returns:
        A list of PublicPerson records. The RSS URLs are official or archived
        public sources where available.
    """

    return [
        PublicPerson(
            person_id="person_001",
            name="Donald Trump",
            category="political_figure",
            country="United States",
            role="President of the United States",
            party="Republican",
            state="National",
            chamber="Executive",
            x_username="realDonaldTrump",
            x_user_id="",
            rss_url=(
                "https://www.whitehouse.gov/briefings-statements/feed/;"
                "https://www.whitehouse.gov/news/feed/"
            ),
            public_profile_url="https://www.whitehouse.gov/administration/donald-j-trump/",
            notes="RSS source uses official White House briefings and statements.",
        ),
        PublicPerson(
            person_id="person_002",
            name="Joe Biden",
            category="political_figure",
            country="United States",
            role="Former President of the United States",
            party="Democratic",
            state="Delaware",
            chamber="Executive",
            x_username="JoeBiden",
            x_user_id="",
            rss_url="https://bidenwhitehouse.archives.gov/briefing-room/feed/",
            public_profile_url="https://joebiden.com/",
            notes="RSS source uses the archived Biden White House briefing room.",
        ),
        PublicPerson(
            person_id="person_003",
            name="Alexandria Ocasio-Cortez",
            category="political_figure",
            country="United States",
            role="U.S. Representative",
            party="Democratic",
            state="New York",
            chamber="House",
            x_username="AOC",
            x_user_id="",
            rss_url="https://ocasio-cortez.house.gov/rss.xml",
            public_profile_url="https://ocasio-cortez.house.gov/",
            notes="RSS source uses the official House website feed.",
        ),
        PublicPerson(
            person_id="person_004",
            name="Bernie Sanders",
            category="political_figure",
            country="United States",
            role="U.S. Senator",
            party="Independent",
            state="Vermont",
            chamber="Senate",
            x_username="BernieSanders",
            x_user_id="",
            rss_url="https://www.sanders.senate.gov/press-releases/feed/",
            public_profile_url="https://www.sanders.senate.gov/",
            notes="RSS source uses the official Senate press release feed.",
        ),
        PublicPerson(
            person_id="person_005",
            name="Ted Cruz",
            category="political_figure",
            country="United States",
            role="U.S. Senator",
            party="Republican",
            state="Texas",
            chamber="Senate",
            x_username="tedcruz",
            x_user_id="",
            rss_url="",
            public_profile_url="https://www.cruz.senate.gov/newsroom/press-releases",
            notes="No stable RSS feed found; collector falls back to official website extraction and optional X API.",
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
