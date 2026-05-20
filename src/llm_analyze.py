"""
Analyze cleaned posts with a large language model.

Input:
    data/clean_posts.csv

Output:
    outputs/analysis_results.csv

The current version uses a deterministic placeholder analyzer. Replace
mock_llm_analyze_text with a real API call after the prompt and output schema
are finalized.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT_PATH = PROJECT_ROOT / "data" / "clean_posts.csv"
DEFAULT_OUTPUT_PATH = PROJECT_ROOT / "outputs" / "analysis_results.csv"

ANALYSIS_COLUMNS = [
    "post_id",
    "person_id",
    "person_name",
    "source_platform",
    "published_at",
    "clean_text",
    "topic",
    "sentiment",
    "stance",
    "keywords",
    "summary",
    "llm_model",
]


def build_analysis_prompt(text: str, person_name: str = "") -> str:
    """
    Build the prompt for one text record.

    Args:
        text: Cleaned post text.
        person_name: Optional public-figure name for context.

    Returns:
        Prompt string to send to the LLM.

    TODO:
        - Define the course project's final label set.
        - Ask the LLM to return strict JSON for reliable parsing.
        - Add examples if zero-shot output is unstable.
    """

    return (
        "You are analyzing public political or social-media text for an "
        "academic course project. Return topic, sentiment, stance, keywords, "
        "and a short summary.\n\n"
        f"Person: {person_name}\n"
        f"Text: {text}\n"
    )


def mock_llm_analyze_text(text: str, person_name: str = "") -> dict[str, str]:
    """
    Return placeholder LLM analysis for one text.

    Args:
        text: Cleaned post text.
        person_name: Optional public-figure name.

    Returns:
        Dictionary with topic, sentiment, stance, keywords, and summary.
    """

    _ = build_analysis_prompt(text=text, person_name=person_name)
    return {
        "topic": "TODO_topic",
        "sentiment": "neutral",
        "stance": "TODO_stance",
        "keywords": "TODO_keyword_1; TODO_keyword_2",
        "summary": text[:120] if text else "TODO_summary",
    }


def analyze_post(row: pd.Series, model_name: str = "mock-llm") -> dict[str, Any]:
    """
    Analyze one cleaned post.

    Args:
        row: One row from clean_posts.csv.
        model_name: LLM model name or placeholder model identifier.

    Returns:
        Analysis record ready for tabular storage.

    TODO:
        - Replace mock_llm_analyze_text with a real LLM client call.
        - Add retry logic and JSON validation.
        - Log failed records for later repair.
    """

    text = str(row.get("clean_text", ""))
    person_name = str(row.get("person_name", ""))
    llm_result = mock_llm_analyze_text(text=text, person_name=person_name)

    return {
        "post_id": row.get("post_id", ""),
        "person_id": row.get("person_id", ""),
        "person_name": person_name,
        "source_platform": row.get("source_platform", ""),
        "published_at": row.get("published_at", ""),
        "clean_text": text,
        "topic": llm_result["topic"],
        "sentiment": llm_result["sentiment"],
        "stance": llm_result["stance"],
        "keywords": llm_result["keywords"],
        "summary": llm_result["summary"],
        "llm_model": model_name,
    }


def analyze_posts(df: pd.DataFrame, model_name: str = "mock-llm") -> pd.DataFrame:
    """
    Analyze every cleaned post.

    Args:
        df: Cleaned posts table.
        model_name: LLM model identifier.

    Returns:
        DataFrame with LLM analysis columns.
    """

    records = [analyze_post(row, model_name=model_name) for _, row in df.iterrows()]
    return pd.DataFrame(records, columns=ANALYSIS_COLUMNS)


def load_clean_posts(input_path: Path = DEFAULT_INPUT_PATH) -> pd.DataFrame:
    """
    Load cleaned posts from CSV.

    Args:
        input_path: Cleaned posts CSV path.

    Returns:
        Cleaned posts DataFrame.
    """

    if not input_path.exists():
        raise FileNotFoundError(
            f"Clean posts file not found: {input_path}. Run data_clean.py first."
        )
    return pd.read_csv(input_path)


def save_analysis_results(
    df: pd.DataFrame, output_path: Path = DEFAULT_OUTPUT_PATH
) -> Path:
    """
    Save LLM analysis results.

    Args:
        df: Analysis results table.
        output_path: Target CSV path.

    Returns:
        The path that was written.
    """

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    return output_path


def parse_args() -> argparse.Namespace:
    """Parse command-line options for LLM analysis."""

    parser = argparse.ArgumentParser(description="Analyze cleaned posts with an LLM.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--model", type=str, default="mock-llm")
    return parser.parse_args()


def main() -> None:
    """Run the placeholder LLM analysis pipeline."""

    args = parse_args()
    clean_df = load_clean_posts(args.input)
    analysis_df = analyze_posts(clean_df, model_name=args.model)
    written_path = save_analysis_results(analysis_df, args.output)
    print(f"Saved {len(analysis_df)} analysis records to {written_path}")


if __name__ == "__main__":
    main()
