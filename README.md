# GitHub 开源雷达与模块隔离流水线（零成本 Actions 脚手架）

一套可直接托管在 **GitHub Actions + GitHub Pages** 的最小可运行脚手架，包含：
- **双轨情报采集**：GitHub Trending + GitHub Search API 定向抓取；
- **前置粗筛与 Git 状态去重**：基于 `data/seen.json` 自动去重与许可证/关键词硬过滤；
- **LLM 语义筛选与结构化输出**：兼容任意 OpenAI 格式接口，自动生成 `docs/index.html`（看板）、`docs/feed.json` 与 `docs/llms.txt`（供下游 Agent 消费）；
- **多模块容器隔离流水线**：通过独立 GitHub Actions Container Job 与 JSON Artifact 实现无耦合扩展。

## 三步上线（零服务器成本）

1. **推送代码到 GitHub 仓库**
   - 建议设为 Public 仓库（免费使用 GitHub Actions 与 GitHub Pages）。
   - 在仓库 `Settings -> Actions -> General -> Workflow permissions` 中勾选 **Read and write permissions**。

2. **配置 Secrets 与 Variables**（`Settings -> Secrets and variables -> Actions`）
   - **Secrets**：
     - `LLM_API_KEY`：任意 OpenAI 兼容模型 Key（不填也可降级为规则模式先跑通）。
     - `NOTIFY_WEBHOOK_URL`（可选）：飞书 / 钉钉 / 企微等通知 Webhook。
   - **Variables**（可选，默认使用 DeepSeek）：
     - `LLM_BASE_URL`：如 `https://api.deepseek.com/v1`
     - `LLM_MODEL`：如 `deepseek-chat`

3. **开启 GitHub Pages 并手动试跑**
   - 在 `Settings -> Pages` 中选择 `Deploy from a branch`，分支选 `main`，目录选 `/docs`。
   - 进入 `Actions` 标签页，选中 `01 - GitHub Monitor & LLM Filter`，点击 **Run workflow** 验证首次运行。

## 本地快速自检

```bash
uv sync
# 离线使用内置样例跑通全链路（不消耗 API 额度）
uv run python scripts/monitor_and_filter.py --dry-run-mock
python3 modules/example_module/run.py --input data/latest.json --output /tmp/mcp_ready.json
```

## 扩展新的开源模块

1. 在 `modules/<module_name>/` 下放置独立脚本及该模块专属依赖；
2. 约定仅通过 `--input data/latest.json --output artifacts/<name>.json` 交换数据，不共享内部代码模型；
3. 在 `.github/workflows/02-module-pipeline.yml` 中新增一个带独立 `container:` 镜像的 Job 即可。
