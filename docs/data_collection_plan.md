# 数据采集任务说明

本文档对应项目拆分后的第一个任务：公众人物公开文本数据采集与清洗。

## 一、任务边界

本任务只负责获取和清洗公开文本数据，稳定产出：

- `data/people.csv`
- `data/raw_posts.csv`
- `data/clean_posts.csv`
- `outputs/data_collection_summary.md`

本任务不负责：

- 大语言模型主题、情感、立场分析
- 可视化图表
- Streamlit 展示系统

## 二、数据源策略

当前代码采用“RSS/官网新闻稿为主，X API 为可选补充”的策略。

优先级：

1. 如果 `people.csv` 中有 `rss_url`，优先采集 RSS。
2. 如果 RSS 不可用或数量不足，尝试从 `public_profile_url` 对应的官网新闻稿页面提取公开文本。
3. 如果本地配置了 `X_BEARER_TOKEN`，再使用 X API 补充剩余文本。
4. 如果没有 `.env` 或没有 token，自动跳过 X API，不会报错退出。

代码会尽量保证每个人最多采集 `20-30` 条文本。默认值是每人 `25` 条。

## 三、如何配置 .env

复制模板：

```powershell
Copy-Item .env.example .env
```

然后编辑 `.env`：

```powershell
notepad .env
```

填写你自己在 X Developer Console 重新生成的 Bearer Token：

```env
X_BEARER_TOKEN=your_new_x_bearer_token
```

注意：

- 不要把真实 token 发到聊天、截图、README、代码或提交记录里。
- `.env` 已经被 `.gitignore` 忽略，不会上传到 GitHub。
- 如果 token 曾经暴露，必须在 X Developer Console 里 Regenerate。

## 四、没有 X API 时如何只用 RSS 跑

如果你没有 X API，或者暂时不想产生 X API 费用，可以直接运行：

```powershell
python .\src\data_collect_people.py
python .\src\data_collect_posts.py --rss-only
```

也可以限制每人最多采集数量：

```powershell
python .\src\data_collect_posts.py --rss-only --limit-per-person 20
```

当 `.env` 不存在、`X_BEARER_TOKEN` 为空、或 token 仍是模板占位值时，程序也会自动跳过 X API。

## 五、常规运行流程

进入项目目录：

```powershell
cd "D:\codex\llm_opinion_leader_mining"
```

生成公众人物列表：

```powershell
python .\src\data_collect_people.py
```

执行数据采集与清洗：

```powershell
python .\src\data_collect_posts.py
```

按日期补充 X API 数据时可以使用：

```powershell
python .\src\data_collect_posts.py --start-date 2026-01-01 --end-date 2026-05-21
```

## 六、如何判断数据采集成功

成功运行后应该存在以下文件：

```text
data/people.csv
data/raw_posts.csv
data/clean_posts.csv
outputs/data_collection_summary.md
```

检查 CSV 前 20 行：

```powershell
python -c "import pandas as pd; print(pd.read_csv('data/raw_posts.csv').head(20)[['name','platform','created_at','title','text','url']].to_string())"
python -c "import pandas as pd; print(pd.read_csv('data/clean_posts.csv').head(20)[['name','party','state','chamber','platform','created_at','title','text','url']].to_string())"
```

成功标准：

- `raw_posts.csv` 不是空文件。
- `clean_posts.csv` 不是空文件。
- `text` 列是正文或摘要文本，不是网页菜单、导航栏或乱码。
- `outputs/data_collection_summary.md` 中的 raw text count 和 clean text count 大于 0。
- summary 中会列出各平台文本数量、各党派文本数量、失败人物列表和 warning。

## 七、当前种子人物

当前 `src/data_collect_people.py` 会生成以下种子人物：

- Donald Trump：White House Briefings & Statements RSS，`@realDonaldTrump`
- Joe Biden：Archived Biden White House Briefing Room RSS，`@JoeBiden`
- Alexandria Ocasio-Cortez：official House RSS，`@AOC`
- Bernie Sanders：official Senate press release RSS，`@BernieSanders`
- Ted Cruz：official Senate newsroom page，`@tedcruz`

正式报告中需要说明样本选择原因、采集时间范围、采集数量和平台限制。

## 八、风险说明

- X API 是可选补充源，可能受权限、付费状态、限流影响。
- 如果 X API 返回 401、402、403、429，程序会打印提示并继续保留 RSS/官网采集结果。
- 本项目仅做课程研究，不做自动发帖、自动互动或非官方 scraping。
