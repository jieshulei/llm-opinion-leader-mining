# 基于大语言模型的社交媒体意见领袖观点挖掘研究

这是一个课程项目的 Python 初始框架，用于后续实现公众人物公开文本数据采集、文本清洗、大语言模型分析、结果可视化和 Streamlit 展示系统。

## 项目目标

- 获取美国国会议员等多个公众人物的公开文本数据
- 清洗和标准化文本数据
- 调用大语言模型完成主题识别、情感分析、立场判断、关键词提取和摘要生成
- 生成主题、情感、关键词等可视化图表
- 使用 Streamlit 构建一个简单展示系统

## 目录结构

```text
.
├── app/
│   └── app.py
├── data/
├── docs/
├── outputs/
├── src/
│   ├── data_collect_people.py
│   ├── data_collect_posts.py
│   ├── data_clean.py
│   ├── llm_analyze.py
│   ├── report_generate.py
│   └── visualization.py
├── README.md
└── requirements.txt
```

## 环境要求

- Windows 11
- Python 3.10 或 Python 3.11

## 安装依赖

建议在项目根目录创建虚拟环境：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

如果系统中同时安装了多个 Python 版本，也可以使用：

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## 建议运行流程

当前版本只提供项目骨架和轻量占位逻辑，后续可按以下顺序逐步完善：

```powershell
python .\src\data_collect_people.py
python .\src\data_collect_posts.py --limit-per-person 5
python .\src\data_clean.py
python .\src\llm_analyze.py
python .\src\visualization.py
python .\src\report_generate.py
streamlit run .\app\app.py
```

## X API 数据采集

数据采集模块使用 X API v2 官方接口，不使用网页 scraping。首次运行前需要复制 `.env.example`：

```powershell
Copy-Item .env.example .env
```

然后在 `.env` 中填写你自己的 `X_BEARER_TOKEN`。不要把 `.env` 上传到 GitHub。

详细说明见：

```text
docs/data_collection_plan.md
```

## 数据文件约定

- `data/people.csv`：公众人物列表
- `data/raw_posts.csv`：原始文本数据
- `data/clean_posts.csv`：清洗后的文本数据
- `outputs/analysis_results.csv`：LLM 分析结果
- `outputs/report.md`：自动生成的报告草稿
- `outputs/*.html`：可视化图表

## 后续 TODO

- 选择合法、可访问的数据来源，例如公开 API、官方网页、公开声明或合规数据集
- 完善数据采集模块，加入 API 鉴权、分页、限流和错误重试
- 明确研究对象、时间范围、议题范围和采样规则
- 接入真实大语言模型 API，并设计结构化输出格式
- 增加人工抽样校验，评估主题、情感和立场判断的可靠性
- 丰富可视化图表和 Streamlit 页面交互
