# GitHub 协作入门流程

本文档记录本项目推荐的 GitHub 协作方式，适合第一次使用 Git 和 GitHub 的课程小组。

## 一、你需要先安装什么

1. 安装 Git for Windows
   - 下载地址：https://git-scm.com/download/win
   - 安装时大部分选项保持默认即可。

2. 可选：安装 GitHub CLI
   - 下载地址：https://cli.github.com/
   - 它可以让你在命令行里创建仓库、登录 GitHub、推送代码。

3. 准备一个 GitHub 账号
   - 官网：https://github.com/

## 二、本项目推荐仓库名

建议仓库名：

```text
llm-opinion-leader-mining
```

建议仓库说明：

```text
A course project for mining public opinion-leader views with large language models.
```

## 三、第一次上传项目的流程

进入项目目录：

```powershell
cd "D:\codex\llm_opinion_leader_mining"
```

初始化 Git 仓库：

```powershell
git init
```

设置你的用户名和邮箱：

```powershell
git config --global user.name "你的GitHub用户名"
git config --global user.email "你的邮箱"
```

查看当前文件状态：

```powershell
git status
```

添加文件：

```powershell
git add .
```

创建第一次提交：

```powershell
git commit -m "Initial project scaffold"
```

## 四、在 GitHub 网页上创建远程仓库

1. 打开 https://github.com/new
2. Repository name 填写 `llm-opinion-leader-mining`
3. 选择 Public 或 Private
4. 不要勾选 Add a README file，因为本地项目里已经有 README.md
5. 点击 Create repository

创建后，GitHub 会显示一个远程仓库地址，例如：

```text
https://github.com/你的用户名/llm-opinion-leader-mining.git
```

## 五、把本地项目连接到 GitHub

把下面命令里的地址换成你的真实仓库地址：

```powershell
git branch -M main
git remote add origin https://github.com/你的用户名/llm-opinion-leader-mining.git
git push -u origin main
```

## 六、组员协作建议

推荐规则：

- `main` 分支放稳定版本。
- 每个人做功能时新建自己的分支。
- 修改完成后发起 Pull Request，再合并到 `main`。
- 不要把 `.env`、API Key、虚拟环境 `.venv`、大量原始数据传到 GitHub。

常用命令：

```powershell
git pull
git checkout -b feature/your-task-name
git add .
git commit -m "Describe your change"
git push -u origin feature/your-task-name
```

## 七、适合本项目的分工方式

- 组员 A：数据采集模块，负责 `src/data_collect_people.py` 和 `src/data_collect_posts.py`
- 组员 B：文本清洗模块，负责 `src/data_clean.py`
- 组员 C：LLM 分析模块，负责 `src/llm_analyze.py`
- 组员 D：可视化和展示系统，负责 `src/visualization.py` 和 `app/app.py`

## 八、遇到问题时先检查

```powershell
git status
git branch
git remote -v
```

把这三条命令的输出发给组员或老师，通常可以快速判断问题出在哪里。
