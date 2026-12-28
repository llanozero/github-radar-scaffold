"""Minimal OpenAI-compatible LLM client for structured repository evaluation."""

import json
import os
import re
from typing import Any
import httpx

from shared.schema import RepoCandidate

SYSTEM_PROMPT = """你是一名资深开源架构师，负责评估 GitHub 仓库是否值得纳入个人自动化与 Agent 工具链。
请严格输出合法的 JSON 对象（不要输出多余解释或 Markdown 围栏），字段如下：
{
  "score": 1-10 的整数（10 为极高价值）,
  "summary": "一句中文概括项目核心能力（<=60字）",
  "architecture_fit": "说明它适合作为哪类独立模块/协议接入（<=80字）",
  "has_mcp_or_api": true 或 false（README 中是否体现 MCP / CLI / HTTP API / SDK 接口）,
  "license_note": "许可证与复用风险简评（<=40字）",
  "integration_idea": "最小化容器隔离或脚本接入建议（<=80字）"
}
"""


def _extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    return json.loads(text)


def evaluate_repo_with_llm(
    repo: RepoCandidate,
    focus_criteria: str,
    timeout: float = 45.0,
) -> dict[str, Any]:
    api_key = os.getenv("LLM_API_KEY", "").strip()
    base_url = (os.getenv("LLM_BASE_URL") or "https://api.deepseek.com/v1").strip().rstrip("/")
    model = (os.getenv("LLM_MODEL") or "deepseek-chat").strip()

    # 若未配置 LLM_API_KEY，自动降级为规则评估，确保脚手架开箱可跑通
    if not api_key:
        readme_lower = (repo.readme_excerpt + " " + repo.description).lower()
        has_api = any(k in readme_lower for k in ("mcp", "api", "cli", "docker", "sdk"))
        base_score = 7 if has_api else 5
        return {
            "score": base_score,
            "summary": repo.description[:60] or f"{repo.full_name}（未配置 LLM_API_KEY，规则降级模式）",
            "architecture_fit": "未配置 LLM_API_KEY，已按关键词启发式粗评。",
            "has_mcp_or_api": has_api,
            "license_note": repo.license_spdx or "未识别许可证，接入前请人工核查",
            "integration_idea": "配置 LLM_API_KEY 后可自动生成针对性隔离与接入方案。",
        }

    user_prompt = (
        f"评估标准：\n{focus_criteria.strip()}\n\n"
        f"仓库信息：\n"
        f"- 名称: {repo.full_name}\n"
        f"- 链接: {repo.url}\n"
        f"- 语言: {repo.language or '未知'} | Stars: {repo.stars} | 许可证: {repo.license_spdx or '未知'}\n"
        f"- 简介: {repo.description or '无'}\n"
        f"- 标签: {', '.join(repo.topics) or '无'}\n"
        f"- README 节选:\n{repo.readme_excerpt or '无 README 内容'}"
    )

    payload = {
        "model": model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    with httpx.Client(timeout=timeout) as client:
        resp = client.post(f"{base_url}/chat/completions", headers=headers, json=payload)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]

    parsed = _extract_json(content)
    return {
        "score": int(parsed.get("score", 0)),
        "summary": str(parsed.get("summary", "")).strip(),
        "architecture_fit": str(parsed.get("architecture_fit", "")).strip(),
        "has_mcp_or_api": bool(parsed.get("has_mcp_or_api", False)),
        "license_note": str(parsed.get("license_note", "")).strip(),
        "integration_idea": str(parsed.get("integration_idea", "")).strip(),
    }
