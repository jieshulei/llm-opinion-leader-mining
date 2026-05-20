"""
Clean raw public text data.

Input:
    data/raw_posts.csv

Output:
    data/clean_posts.csv

The current implementation only performs minimal text normalization. Add
project-specific cleaning rules after the final data source is selected.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT_PATH = PROJECT_ROOT / "data" / "raw_posts.csv"
DEFAULT_OUTPUT_PATH = PROJECT_ROOT / "data" / "clean_posts.csv"


def normalize_text(text: str) -> str:
    """
    Normalize one text string.

    Args:
        text: Raw post text.

    Returns:
        Cleaned text string.

    TODO:
        - Decide whether to keep hashtags, mentions, emojis, and URLs.
        - Add language detection if the sample may contain multiple languages.
        - Add duplicate and near-duplicate detection.
    """

    if not isinstance(text, str):
        return ""

    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def clean_posts(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean a raw posts DataFrame.

    Args:
        df: Raw posts table with at least a text column.

    Returns:
        Cleaned posts table with a clean_text column.
    """

    cleaned_df = df.copy()
    if "text" not in cleaned_df.columns:
        cleaned_df["text"] = ""

    cleaned_df["clean_text"] = cleaned_df["text"].apply(normalize_text)
    cleaned_df = cleaned_df[cleaned_df["clean_text"].str.len() > 0].copy()
    return cleaned_df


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
    return parser.parse_args()


def main() -> None:
    """Run the text-cleaning pipeline."""

    args = parse_args()
    raw_df = load_raw_posts(args.input)
    clean_df = clean_posts(raw_df)
    written_path = save_clean_posts(clean_df, args.output)
    print(f"Saved {len(clean_df)} cleaned posts to {written_path}")


if __name__ == "__main__":
    main()
