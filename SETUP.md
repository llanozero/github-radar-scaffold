# GitHub 开源雷达仓库开辟与 Skill 接入指南

本文档用于将零成本 **GitHub Actions 开源雷达与多仓隔离流水线** 快速落地为一个可运行的 GitHub 仓库，并在仓库内标准放置配套的 **Agent Skills**，实现“云端自动监控 + 本地 Agent 协作扩展”的闭环。

## 一、 仓库目标结构

解压最新版 `github-radar-scaffold.zip` 后，仓库包含以下核心目录（已内置相关 Skills）：

```text
github-radar-scaffold/
├── .github/workflows/
│   ├── 01-monitor-and-filter.yml      # 每日定时采集 + 去重 + LLM 语义评分 + 发布 Pages
│   └── 02-module-pipeline.yml         # 多开源模块独立容器隔离运行示例
├── scripts/
│   └── monitor_and_filter.py          # 主流水线（Trending + Search API + 粗筛 + LLM + 渲染）
├── shared/                            # 公共协议契约、Git 去重、OpenAI 兼容 LLM 客户端
├── modules/
│   └── example_module/run.py          # 独立模块示例（仅通过 JSON 契约交接数据）
├── skills/                            # 仓库级 Agent Skills（随仓库版本控制与复用）
│   ├── awesome-project-finder-v2/
│   │   ├── SKILL.md                   # Awesome 生态项目发现、验活与选型漏斗
│   │   └── references/
│   │       └── awesome-sources.md     # 已整理的元仓库、开放 API 与 404 避坑清单
│   └── github-radar-ops/
│       └── SKILL.md                   # 本仓库专属运维与新增隔离模块的标准作业 Skill
├── data/
│   └── seen.json                      # 增量去重状态库（由 Actions 自动回写）
├── config.yaml                        # 监控源、硬规则粗筛、LLM 评分标准配置
├── pyproject.toml                     # uv 依赖定义
└── README.md
```

## 二、 第一步：开辟并初始化 GitHub 仓库

建议创建 **Public 仓库**，以零成本使用 GitHub Actions 定时任务与 GitHub Pages 静态看板。

### 方式 A：使用 GitHub CLI 一键建仓（推荐）

```bash
# 1. 解压脚手架并进入目录
unzip github-radar-scaffold.zip
cd github-radar-scaffold

# 2. 初始化 Git 并提交初始代码
git init -b main
git add .
git commit -m "feat: init github radar scaffold with skills"

# 3. 使用 gh 一键创建远程 Public 仓库并推送（可按需修改仓库名）
gh repo create github-radar-scaffold --public --source=. --remote=origin --push
```

### 方式 B：GitHub 网页端手动建仓

1. 打开 [github.com/new](https://github.com/new)，填写仓库名（如 `github-radar-scaffold`），选择 **Public**，不要勾选自动生成 README 或 `.gitignore`。
2. 在本地解压目录执行：

```bash
cd github-radar-scaffold
git init -b main
git add .
git commit -m "feat: init github radar scaffold with skills"
git remote add origin https://github.com/<你的用户名>/github-radar-scaffold.git
git push -u origin main
```

## 三、 第二步：开启零成本自动化配置

仓库推送完成后，在 GitHub 网页端按顺序完成以下 3 项配置：

1. **授予 Actions 写权限**
   - 路径：`Settings -> Actions -> General -> Workflow permissions`
   - 勾选 **Read and write permissions** 并保存（用于自动回写 `data/seen.json`、`data/latest.json` 与 `docs/`）。

2. **配置 Secrets 与 Variables**
   - 路径：`Settings -> Secrets and variables -> Actions`
   - **Repository secrets**（点击 `New repository secret`）：
     - `LLM_API_KEY`：任意 OpenAI 兼容接口的 Key（例如 DeepSeek、智谱、OpenRouter 等；不填时会自动降级为关键词规则评分模式，仍可跑通全链路）。
     - `NOTIFY_WEBHOOK_URL`（可选）：飞书 / 钉钉 / 企业微信等机器人 Webhook 地址。
   - **Repository variables**（可选，默认使用 DeepSeek）：
     - `LLM_BASE_URL`：如 `https://api.deepseek.com/v1`
     - `LLM_MODEL`：如 `deepseek-chat`

3. **开启 GitHub Pages 并首次试跑**
   - 路径：`Settings -> Pages -> Build and deployment`
   - Source 选择 **Deploy from a branch**，Branch 选 **main**，目录选 **/docs**，点击 Save。
   - 进入仓库顶部 **Actions** 标签页，选择 `01 - GitHub Monitor & LLM Filter`，点击 **Run workflow** 验证首次运行。成功后即可访问 `https://<你的用户名>.github.io/github-radar-scaffold/`（以及 `/feed.json` 与 `/llms.txt`）。

## 四、 第三步：放入并复用相关 Skills

脚手架已在 `skills/` 目录下内置两套互补的 Skill，分别对应架构文档中的“探索性宽泛能力”与“主干确定性约束”：

| Skill 目录 | 定位 | 适用场景 |
| :--- | :--- | :--- |
| `skills/awesome-project-finder-v2/` | 上游情报发现与验活 | 借助 Awesome 元列表、开放 API 与 GitHub 原生语法发现细分领域开源项目，剔除 404 导航站与停更僵尸库 |
| `skills/github-radar-ops/` | 本仓库专属运维与扩展 | 指导 AI 编程助手规范修改 `config.yaml`、接入新数据源、按 JSON 契约新增容器隔离模块并运行本地离线自检 |

### 在本地 AI 编程工具中挂载仓库 Skills

如果你使用 Claude Code、Cursor 或其他支持本地目录 Skills 的 Agent，可在仓库根目录建立软链接，让工具自动发现这些 Skill（不污染原目录结构）：

```bash
# 示例：挂载到 Claude Code 项目级 skills 目录
mkdir -p .claude
ln -s ../skills .claude/skills
```

## 五、 推荐接入的已验活数据源与扩展工具

后续如需扩充监控源或在本机搭建多仓 MCP 聚合环境，可直接参考本次验活的活跃资源（已避开 404 站及已归档的 `docker/mcp-gateway`、`metatool-ai/metamcp`）：

| 名称 | 链接 | 接入方式与用途 |
| :--- | :--- | :--- |
| Ecosyste.ms: Awesome | https://awesome.ecosyste.ms/ | 提供免鉴权开放 REST API（默认 5,000 次/小时），适合扩展为第三情报源 |
| Track Awesome List | https://github.com/trackawesomelist/trackawesomelist | 追踪 500+ Awesome 仓库每日增量，支持 RSS 与仓库 Markdown 直读 |
| TensorBlock MCP Index | https://github.com/TensorBlock/awesome-mcp-servers | 提供免费托管 REST API（含 `/v1/servers/recent`），专门追踪新增 MCP Server |
| ToolHive | https://github.com/stacklok/toolhive | 本机或 K8s 容器化隔离运行多个 MCP Server（Apache-2.0） |
| Unla | https://github.com/AmoyLab/Unla | 零代码通过 YAML 将存量 REST/gRPC/WebSocket API 转为 MCP 端点 |
| mcpproxy-go | https://github.com/smart-mcp-proxy/mcpproxy-go | 单二进制本地 MCP 代理，支持 BM25 按需工具检索与审计日志 |

## 六、 上线验收清单

- [ ] 本地运行 `uv sync && uv run python scripts/monitor_and_filter.py --dry-run-mock` 通过且生成 `data/latest.json` 与 `docs/index.html`
- [ ] 本地运行 `python3 modules/example_module/run.py --input data/latest.json --output /tmp/mcp_ready.json` 输出正常 JSON
- [ ] GitHub 仓库已开启 Actions `Read and write permissions`
- [ ] `01 - GitHub Monitor & LLM Filter` 手动触发成功并自动提交 `data/` 与 `docs/`
- [ ] GitHub Pages 页面及 `docs/llms.txt` 可正常访问
- [ ] `skills/awesome-project-finder-v2/` 与 `skills/github-radar-ops/` 已随仓库提交并可被本地 Agent 读取
