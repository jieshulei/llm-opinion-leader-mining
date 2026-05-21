# 项目任务拆分

项目题目：基于大语言模型的社交媒体意见领袖观点挖掘研究

## 任务一：数据采集与清洗

目标：

- 确定研究对象，例如 Donald Trump、Joe Biden、Bernie Sanders 等公众人物。
- 通过合法公开来源获取文本数据。
- 将原始文本整理成统一 CSV。
- 对文本进行基础清洗，生成后续分析可用的数据。

主要文件：

- `src/data_collect_people.py`
- `src/data_collect_posts.py`
- `src/data_clean.py`
- `docs/data_collection_plan.md`

交付物：

- `data/people.csv`
- `data/raw_posts.csv`
- `data/clean_posts.csv`
- 数据采集说明文档

注意事项：

- 不要上传 `.env`、API Token、个人账号密码。
- X 数据采集使用官方 API，不使用网页 scraping 或浏览器自动化。
- 先小规模测试，再扩大采集量。

## 任务二：大语言模型观点挖掘

目标：

- 对清洗后的文本调用大语言模型。
- 识别主题、情感、立场、关键词和摘要。
- 输出结构化分析结果。

主要文件：

- `src/llm_analyze.py`

交付物：

- `outputs/analysis_results.csv`
- LLM 提示词说明
- 抽样检查记录

注意事项：

- LLM API Key 必须放在 `.env`。
- 输出尽量使用 JSON 或 CSV 结构化格式。
- 需要人工抽样检查模型判断是否合理。

## 任务三：结果分析、可视化与展示

目标：

- 统计主题、情感、立场和关键词。
- 生成可视化图表。
- 使用 Streamlit 搭建一个简单展示系统。
- 整合最终课程报告。

主要文件：

- `src/visualization.py`
- `src/report_generate.py`
- `app/app.py`

交付物：

- `outputs/*.html`
- `outputs/report.md`
- Streamlit 展示页面
- 最终课程报告材料

注意事项：

- 图表要服务于报告结论，不只是展示数量。
- 展示系统应能读取已有 CSV，不依赖重新采集数据。
- 报告中要说明样本范围、模型局限和伦理风险。
