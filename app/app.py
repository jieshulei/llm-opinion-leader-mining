"""
Streamlit demo app for the opinion-mining project.

Run from the project root:
    streamlit run .\\app\\app.py

The app reads generated CSV files from data/ and outputs/. It is intentionally
simple so the analysis pipeline can be developed first.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PEOPLE_PATH = PROJECT_ROOT / "data" / "people.csv"
CLEAN_POSTS_PATH = PROJECT_ROOT / "data" / "clean_posts.csv"
ANALYSIS_PATH = PROJECT_ROOT / "outputs" / "analysis_results.csv"


def load_csv_if_exists(path: Path) -> pd.DataFrame:
    """
    Load a CSV file if it exists.

    Args:
        path: CSV path.

    Returns:
        DataFrame. Empty when the file does not exist.
    """

    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def render_metrics(people_df: pd.DataFrame, posts_df: pd.DataFrame, analysis_df: pd.DataFrame) -> None:
    """
    Render top-level project metrics.

    Args:
        people_df: Public-figure table.
        posts_df: Cleaned posts table.
        analysis_df: LLM analysis table.
    """

    col1, col2, col3 = st.columns(3)
    col1.metric("公众人物", len(people_df))
    col2.metric("清洗文本", len(posts_df))
    col3.metric("分析结果", len(analysis_df))


def render_analysis_charts(analysis_df: pd.DataFrame) -> None:
    """
    Render simple in-app charts from analysis results.

    Args:
        analysis_df: LLM analysis table.

    TODO:
        - Add filters by person, time range, topic, and stance.
        - Add keyword visualization and source-platform comparison.
    """

    if analysis_df.empty:
        st.info("暂无分析结果。请先运行 src/llm_analyze.py。")
        return

    if "topic" in analysis_df.columns:
        st.subheader("主题分布")
        st.bar_chart(analysis_df["topic"].fillna("unknown").value_counts())

    if "sentiment" in analysis_df.columns:
        st.subheader("情感分布")
        st.bar_chart(analysis_df["sentiment"].fillna("unknown").value_counts())


def render_data_preview(
    people_df: pd.DataFrame, posts_df: pd.DataFrame, analysis_df: pd.DataFrame
) -> None:
    """
    Render expandable data previews.

    Args:
        people_df: Public-figure table.
        posts_df: Cleaned posts table.
        analysis_df: LLM analysis table.
    """

    with st.expander("公众人物列表", expanded=False):
        st.dataframe(people_df, use_container_width=True)

    with st.expander("清洗后文本", expanded=False):
        st.dataframe(posts_df, use_container_width=True)

    with st.expander("LLM 分析结果", expanded=True):
        st.dataframe(analysis_df, use_container_width=True)


def main() -> None:
    """Render the Streamlit app."""

    st.set_page_config(page_title="意见领袖观点挖掘", layout="wide")
    st.title("基于大语言模型的社交媒体意见领袖观点挖掘研究")

    people_df = load_csv_if_exists(PEOPLE_PATH)
    posts_df = load_csv_if_exists(CLEAN_POSTS_PATH)
    analysis_df = load_csv_if_exists(ANALYSIS_PATH)

    render_metrics(people_df, posts_df, analysis_df)
    render_analysis_charts(analysis_df)
    render_data_preview(people_df, posts_df, analysis_df)


if __name__ == "__main__":
    main()
