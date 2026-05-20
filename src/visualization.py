"""
Generate visualization files from LLM analysis results.

Input:
    outputs/analysis_results.csv

Output:
    outputs/topic_distribution.html
    outputs/sentiment_distribution.html

The current version creates simple Plotly charts when data is available.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import plotly.express as px


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT_PATH = PROJECT_ROOT / "outputs" / "analysis_results.csv"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "outputs"


def load_analysis_results(input_path: Path = DEFAULT_INPUT_PATH) -> pd.DataFrame:
    """
    Load LLM analysis results.

    Args:
        input_path: Analysis CSV path.

    Returns:
        Analysis results DataFrame.
    """

    if not input_path.exists():
        raise FileNotFoundError(
            f"Analysis file not found: {input_path}. Run llm_analyze.py first."
        )
    return pd.read_csv(input_path)


def save_empty_chart(message: str, output_path: Path) -> Path:
    """
    Save a minimal HTML placeholder when no chart data exists.

    Args:
        message: Message to display.
        output_path: Target HTML path.

    Returns:
        The path that was written.
    """

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        f"<html><body><p>{message}</p></body></html>",
        encoding="utf-8",
    )
    return output_path


def plot_topic_distribution(df: pd.DataFrame, output_dir: Path) -> Path:
    """
    Create a topic distribution chart.

    Args:
        df: Analysis results table.
        output_dir: Directory for generated chart files.

    Returns:
        Path to the saved HTML chart.
    """

    output_path = output_dir / "topic_distribution.html"
    if df.empty or "topic" not in df.columns:
        return save_empty_chart("No topic data available yet.", output_path)

    topic_counts = df["topic"].fillna("unknown").value_counts().reset_index()
    topic_counts.columns = ["topic", "count"]
    fig = px.bar(topic_counts, x="topic", y="count", title="Topic Distribution")
    fig.write_html(output_path)
    return output_path


def plot_sentiment_distribution(df: pd.DataFrame, output_dir: Path) -> Path:
    """
    Create a sentiment distribution chart.

    Args:
        df: Analysis results table.
        output_dir: Directory for generated chart files.

    Returns:
        Path to the saved HTML chart.
    """

    output_path = output_dir / "sentiment_distribution.html"
    if df.empty or "sentiment" not in df.columns:
        return save_empty_chart("No sentiment data available yet.", output_path)

    sentiment_counts = df["sentiment"].fillna("unknown").value_counts().reset_index()
    sentiment_counts.columns = ["sentiment", "count"]
    fig = px.pie(
        sentiment_counts,
        names="sentiment",
        values="count",
        title="Sentiment Distribution",
    )
    fig.write_html(output_path)
    return output_path


def generate_all_charts(df: pd.DataFrame, output_dir: Path = DEFAULT_OUTPUT_DIR) -> list[Path]:
    """
    Generate all project charts.

    Args:
        df: Analysis results table.
        output_dir: Directory for generated chart files.

    Returns:
        List of generated chart paths.

    TODO:
        - Add stance distribution by public figure.
        - Add keyword frequency and word cloud.
        - Add timeline charts after collection dates are reliable.
    """

    output_dir.mkdir(parents=True, exist_ok=True)
    return [
        plot_topic_distribution(df, output_dir),
        plot_sentiment_distribution(df, output_dir),
    ]


def parse_args() -> argparse.Namespace:
    """Parse command-line options for visualization."""

    parser = argparse.ArgumentParser(description="Generate visualization charts.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT_PATH)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    return parser.parse_args()


def main() -> None:
    """Run the visualization pipeline."""

    args = parse_args()
    analysis_df = load_analysis_results(args.input)
    chart_paths = generate_all_charts(analysis_df, args.output_dir)
    for chart_path in chart_paths:
        print(f"Saved chart to {chart_path}")


if __name__ == "__main__":
    main()
