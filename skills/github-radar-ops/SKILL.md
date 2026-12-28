---
name: github-radar-ops
description: 本仓库专属运维与扩展指南。当需要修改 GitHub 监控关键词与过滤规则、接入新的 Awesome/RSS/API 情报源、按 JSON 契约新增容器隔离模块，或本地回归测试流水线时使用。
---
# GitHub Radar Ops

## 1. 核心架构红线

- **契约优先，不共享领域模型**：`modules/<name>/` 下的独立模块严禁 import `shared/` 内部代码，必须仅通过命令行参数（`--input data/latest.json --output artifacts/<name>.json`）交换标准 JSON。
- **环境严格隔离**：新增依赖冲突的开源模块时，必须在 `.github/workflows/02-module-pipeline.yml` 中配置独立的 `container:` 镜像或独立虚拟环境，跑完即销毁。
- **前置粗筛控成本**：调整监控源时，优先在 `config.yaml` 的 `prefilter` 中收紧 `min_stars`、`denied_licenses`、`exclude_keywords` 和 `max_items_to_llm`，避免把噪声仓库送入 LLM。

## 2. 常见操作路径

1. **调整监控主题与评分标准**：编辑 `config.yaml` 中的 `sources.search_api.queries` 与 `llm_filter.focus_criteria`。
2. **新增情报源**（如 Ecosyste.ms Awesome API、Track Awesome List RSS 或 TensorBlock MCP Index API）：
   - 在 `scripts/monitor_and_filter.py` 中新增独立的 `fetch_<source>()` 函数，返回 `list[RepoCandidate]`；
   - 在 `config.yaml` 增加开关配置，确保单源失败仅打印 `[WARN]` 而不中断主流水线。
3. **新增隔离模块**：
   - 在 `modules/<module_name>/run.py` 实现独立入口；
   - 在 `.github/workflows/02-module-pipeline.yml` 增加对应 Job，并通过 `actions/upload-artifact` 交接输出。

## 3. 提交前必做离线自检

```bash
uv run python scripts/monitor_and_filter.py --dry-run-mock
python3 modules/example_module/run.py --input data/latest.json --output /tmp/mcp_ready.json
```

确认脚本退出码为 0、YAML 语法合法、且不把 `.env` 或真实密钥提交到 Git。
