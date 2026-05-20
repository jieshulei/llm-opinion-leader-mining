"""
Generate a simple Markdown report draft.

Input:
    outputs/analysis_results.csv

Output:
    outputs/report.md

This module creates a lightweight report shell that can later be expanded into
the final course report.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT_PATH = PROJECT_ROOT / "outputs" / "analysis_results.csv"
DEFAULT_OUTPUT_PATH = PROJECT_ROOT / "outputs" / "report.md"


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


def build_report_markdown(df: pd.DataFrame) -> str:
    """
    Build a Markdown report draft.

    Args:
        df: Analysis results table.

    Returns:
        Markdown report content.

    TODO:
        - Add research questions and literature review.
        - Add methodology details for sampling, prompts, and validation.
        - Add chart references and interpretation.
        - Add limitations and ethics discussion.
    """

    total_posts = len(df)
    total_people = df["person_id"].nunique() if "person_id" in df.columns else 0

    return f"""# 研究报告草稿

## 题目

基于大语言模型的社交媒体意见领袖观点挖掘研究

## 一、研究目标

本项目计划采集美国国会议员等公众人物的公开文本数据，使用大语言模型进行主题识别、情感分析、立场判断、关键词提取和摘要生成，并通过可视化系统展示分析结果。

## 二、当前数据概况

- 已分析文本数量：{total_posts}
- 涉及公众人物数量：{total_people}

## 三、方法设计

TODO: 补充数据来源、采样范围、清洗规则、LLM 提示词设计和结构化输出格式。

## 四、初步结果

TODO: 根据 outputs 目录中的图表和 analysis_results.csv 补充结果解释。

## 五、局限性

TODO: 讨论平台数据偏差、模型误判、提示词敏感性、公众人物样本选择偏差等问题。

## 六、后续工作

TODO: 完善真实数据采集、人工抽样验证、可视化展示和最终论文写作。
"""


def save_report(markdown: str, output_path: Path = DEFAULT_OUTPUT_PATH) -> Path:
    """
    Save the Markdown report.

    Args:
        markdown: Report content.
        output_path: Target Markdown path.

    Returns:
        The path that was written.
    """

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    return output_path


def parse_args() -> argparse.Namespace:
    """Parse command-line options for report generation."""

    parser = argparse.ArgumentParser(description="Generate a Markdown report draft.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    return parser.parse_args()


def main() -> None:
    """Run the report-generation pipeline."""

    args = parse_args()
    analysis_df = load_analysis_results(args.input)
    markdown = build_report_markdown(analysis_df)
    written_path = save_report(markdown, args.output)
    print(f"Saved report to {written_path}")


if __name__ == "__main__":
    main()
