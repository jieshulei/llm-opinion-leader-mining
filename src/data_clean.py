"""Clean raw public text data.

Input:
    data/raw_posts.csv

Output:
    data/clean_posts.csv
"""

from __future__ import annotations

import argparse
import html
import re
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT_PATH = PROJECT_ROOT / "data" / "raw_posts.csv"
DEFAULT_OUTPUT_PATH = PROJECT_ROOT / "data" / "clean_posts.csv"
DEFAULT_MIN_TEXT_LENGTH = 40

PREFERRED_COLUMNS = [
    "person_id",
    "name",
    "party",
    "state",
    "chamber",
    "platform",
    "created_at",
    "title",
    "text",
    "url",
]


def normalize_text(text: str) -> str:
    """
    Normalize one text string.

    Args:
        text: Raw post text.

    Returns:
        Cleaned text string.
    """

    if not isinstance(text, str):
        return ""

    text = html.unescape(text)
    text = re.sub(r"<script[\s\S]*?</script>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"<style[\s\S]*?</style>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"www\.\S+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def clean_posts(
    df: pd.DataFrame,
    *,
    min_text_length: int = DEFAULT_MIN_TEXT_LENGTH,
) -> pd.DataFrame:
    """
    Clean a raw posts DataFrame.

    Args:
        df: Raw posts table with at least a text column.
        min_text_length: Minimum cleaned text length to keep.

    Returns:
        Cleaned posts table. The text column contains cleaned text and raw_text
        keeps the original source text.
    """

    cleaned_df = df.copy()
    for column in PREFERRED_COLUMNS:
        if column not in cleaned_df.columns:
            cleaned_df[column] = ""

    cleaned_df["raw_text"] = cleaned_df["text"].fillna("").astype(str)
    cleaned_df["title"] = cleaned_df["title"].fillna("").astype(str).apply(normalize_text)
    cleaned_df["text"] = cleaned_df["raw_text"].apply(normalize_text)
    cleaned_df["text_length"] = cleaned_df["text"].str.len()
    cleaned_df = cleaned_df[cleaned_df["text_length"] >= min_text_length].copy()

    has_url = cleaned_df["url"].fillna("").astype(str).str.strip() != ""
    with_url = cleaned_df[has_url].drop_duplicates(subset=["url"]).copy()
    without_url = cleaned_df[~has_url].copy()
    cleaned_df = pd.concat([with_url, without_url], ignore_index=True)

    cleaned_df["dedupe_key"] = (
        cleaned_df["name"].fillna("").astype(str).str.lower().str.strip()
        + "|"
        + cleaned_df["text"].str.lower().str.replace(r"\W+", " ", regex=True).str.strip()
    )
    cleaned_df = cleaned_df.drop_duplicates(subset=["dedupe_key"]).copy()
    cleaned_df = cleaned_df.drop(columns=["dedupe_key"])

    leading_columns = [column for column in PREFERRED_COLUMNS if column in cleaned_df.columns]
    remaining_columns = [
        column for column in cleaned_df.columns if column not in leading_columns
    ]
    return cleaned_df[leading_columns + remaining_columns]


def load_raw_posts(input_path: Path = DEFAULT_INPUT_PATH) -> pd.DataFrame:
    """
    Load raw posts from CSV.

    Args:
        input_path: Raw posts CSV path.

    Returns:
        Raw posts DataFrame.
    """

    if not input_path.exists():
        raise FileNotFoundError(
            f"Raw posts file not found: {input_path}. Run data_collect_posts.py first."
        )
    return pd.read_csv(input_path)


def save_clean_posts(df: pd.DataFrame, output_path: Path = DEFAULT_OUTPUT_PATH) -> Path:
    """
    Save cleaned posts to CSV.

    Args:
        df: Cleaned posts table.
        output_path: Target CSV path.

    Returns:
        The path that was written.
    """

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    return output_path


def parse_args() -> argparse.Namespace:
    """Parse command-line options for cleaning."""

    parser = argparse.ArgumentParser(description="Clean raw text posts.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--min-text-length", type=int, default=DEFAULT_MIN_TEXT_LENGTH)
    return parser.parse_args()


def main() -> None:
    """Run the text-cleaning pipeline."""

    args = parse_args()
    raw_df = load_raw_posts(args.input)
    clean_df = clean_posts(raw_df, min_text_length=args.min_text_length)
    written_path = save_clean_posts(clean_df, args.output)
    print(f"Saved {len(clean_df)} cleaned posts to {written_path}")


if __name__ == "__main__":
    main()
