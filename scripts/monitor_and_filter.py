#!/usr/bin/env python3
"""Stage 1-3: Fetch GitHub Trending & Search API, prefilter, dedup, LLM evaluate, and publish."""

import argparse
import base64
from datetime import datetime, timedelta, timezone
import html
import json
import os
from pathlib import Path
import sys
from typing import Any

from bs4 import BeautifulSoup
import httpx
import yaml

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shared.dedup import load_seen, prune_seen, save_seen
from shared.llm import evaluate_repo_with_llm
from shared.schema import EvaluatedRepo, RepoCandidate

GITHUB_API = "https://api.github.com"


def github_headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "github-radar-scaffold/0.1",
    }
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def fetch_trending(client: httpx.Client, languages: list[str], since: str) -> list[RepoCandidate]:
    results: list[RepoCandidate] = []
    for lang in languages:
        url = f"https://github.com/trending/{lang}?since={since}" if lang else f"https://github.com/trending?since={since}"
        try:
            resp = client.get(url, headers={"User-Agent": "github-radar-scaffold/0.1"}, follow_redirects=True)
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            print(f"[WARN] Trending fetch failed for {url}: {exc}", file=sys.stderr)
            continue

        soup = BeautifulSoup(resp.text, "html.parser")
        for article in soup.select("article.Box-row"):
            a_tag = article.select_one("h2 a")
            if not a_tag or not a_tag.get("href"):
                continue
            full_name = a_tag["href"].strip("/").replace(" ", "")
            desc_el = article.select_one("p")
            desc = desc_el.get_text(" ", strip=True) if desc_el else ""
            lang_el = article.select_one('[itemprop="programmingLanguage"]')
            detected_lang = lang_el.get_text(strip=True) if lang_el else lang
            star_el = article.select_one('a[href$="/stargazers"]')
            stars_raw = star_el.get_text(strip=True).replace(",", "") if star_el else "0"
            stars = int(stars_raw) if stars_raw.isdigit() else 0

            results.append(
                RepoCandidate(
                    full_name=full_name,
                    url=f"https://github.com/{full_name}",
                    description=desc,
                    language=detected_lang,
                    stars=stars,
                    source="trending",
                )
            )
    return results


def fetch_search_api(
    client: httpx.Client,
    queries: list[str],
    pushed_within_days: int,
    per_query_limit: int,
) -> list[RepoCandidate]:
    since_date = (datetime.now(timezone.utc) - timedelta(days=pushed_within_days)).strftime("%Y-%m-%d")
    results: list[RepoCandidate] = []
    for q in queries:
        full_q = f"{q} pushed:>={since_date}"
        try:
            resp = client.get(
                f"{GITHUB_API}/search/repositories",
                headers=github_headers(),
                params={"q": full_q, "sort": "stars", "order": "desc", "per_page": per_query_limit},
            )
            resp.raise_for_status()
            items = resp.json().get("items", [])
        except httpx.HTTPError as exc:
            print(f"[WARN] Search API failed for query '{full_q}': {exc}", file=sys.stderr)
            continue

        for item in items:
            lic = (item.get("license") or {}).get("spdx_id") or ""
            results.append(
                RepoCandidate(
                    full_name=item["full_name"],
                    url=item["html_url"],
                    description=item.get("description") or "",
                    language=item.get("language") or "",
                    stars=int(item.get("stargazers_count", 0)),
                    license_spdx="" if lic == "NOASSERTION" else lic,
                    topics=item.get("topics") or [],
                    source="search_api",
                    pushed_at=item.get("pushed_at") or "",
                    is_fork=bool(item.get("fork", False)),
                )
            )
    return results


def enrich_metadata_and_readme(client: httpx.Client, repo: RepoCandidate, max_chars: int) -> None:
    # 补全 Trending 缺失的许可证与精确星标
    if not repo.license_spdx or repo.stars == 0:
        try:
            meta_resp = client.get(f"{GITHUB_API}/repos/{repo.full_name}", headers=github_headers())
            if meta_resp.status_code == 200:
                meta = meta_resp.json()
                repo.stars = int(meta.get("stargazers_count", repo.stars))
                repo.is_fork = bool(meta.get("fork", repo.is_fork))
                repo.pushed_at = meta.get("pushed_at") or repo.pushed_at
                repo.topics = meta.get("topics") or repo.topics
                lic = (meta.get("license") or {}).get("spdx_id") or ""
                repo.license_spdx = "" if lic == "NOASSERTION" else lic
        except httpx.HTTPError:
            pass

    try:
        rd_resp = client.get(f"{GITHUB_API}/repos/{repo.full_name}/readme", headers=github_headers())
        if rd_resp.status_code == 200:
            encoded = rd_resp.json().get("content", "")
            decoded = base64.b64decode(encoded).decode("utf-8", errors="ignore")
            repo.readme_excerpt = decoded[:max_chars]
    except Exception:
        pass


def passes_prefilter(repo: RepoCandidate, rules: dict[str, Any]) -> bool:
    if rules.get("exclude_forks", True) and repo.is_fork:
        return False
    if repo.stars < int(rules.get("min_stars", 0)):
        return False
    denied_licenses = {x.upper() for x in rules.get("denied_licenses", [])}
    if repo.license_spdx and repo.license_spdx.upper() in denied_licenses:
        return False
    haystack = f"{repo.full_name} {repo.description} {' '.join(repo.topics)}".lower()
    for kw in rules.get("exclude_keywords", []):
        if kw.lower() in haystack:
            return False
    return True


def render_outputs(
    items: list[dict[str, Any]],
    site_title: str,
    data_dir: Path,
    docs_dir: Path,
) -> None:
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    data_dir.mkdir(parents=True, exist_ok=True)
    docs_dir.mkdir(parents=True, exist_ok=True)

    payload = {"updated_at": now_iso, "count": len(items), "items": items}
    (data_dir / "latest.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 1. JSON Feed（供下游脚本或 RSS/Agent 消费）
    feed = {
        "version": "https://jsonfeed.org/version/1.1",
        "title": site_title,
        "date_modified": now_iso,
        "items": [
            {
                "id": it["full_name"],
                "url": it["url"],
                "title": f"[{it['score']}/10] {it['full_name']} ({it['stars']}★)",
                "content_text": f"{it['summary']} | 架构适配: {it['architecture_fit']} | 接入建议: {it['integration_idea']}",
                "date_published": it["evaluated_at"],
                "tags": [t for t in [it["language"], it["license_spdx"], it["source"]] if t],
            }
            for it in items
        ],
    }
    (docs_dir / "feed.json").write_text(json.dumps(feed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 2. llms.txt（供大模型/Agent 一键读取的结构化上下文）
    lines = [f"# {site_title}", f"Updated: {now_iso}", ""]
    for it in items:
        lines.extend(
            [
                f"## {it['full_name']} ({it['score']}/10 | {it['stars']}★ | {it['language'] or 'N/A'} | {it['license_spdx'] or 'Unknown'})",
                f"- URL: {it['url']}",
                f"- 摘要: {it['summary']}",
                f"- 架构适配: {it['architecture_fit']}",
                f"- MCP/API 就绪: {'是' if it['has_mcp_or_api'] else '否'} | 协议风险: {it['license_note']}",
                f"- 接入建议: {it['integration_idea']}",
                "",
            ]
        )
    (docs_dir / "llms.txt").write_text("\n".join(lines), encoding="utf-8")

    # 3. GitHub Pages 静态看板
    cards = []
    for it in items:
        cards.append(
            f"""<article class="card">
  <div class="meta">
    <span class="badge score">{it['score']}/10</span>
    <span class="badge">{html.escape(it['language'] or 'Other')}</span>
    <span class="badge">★ {it['stars']}</span>
    <span class="badge">{html.escape(it['license_spdx'] or 'No License')}</span>
  </div>
  <h2><a href="{html.escape(it['url'])}" target="_blank" rel="noopener">{html.escape(it['full_name'])}</a></h2>
  <p class="summary">{html.escape(it['summary'])}</p>
  <p><strong>架构适配：</strong>{html.escape(it['architecture_fit'])}</p>
  <p><strong>接入建议：</strong>{html.escape(it['integration_idea'])}</p>
  <p class="muted">协议简评：{html.escape(it['license_note'])} · 来源：{html.escape(it['source'])}</p>
</article>"""
        )
    cards_html = "\n".join(cards) if cards else '<p class="muted">暂无新增高分精选项目。</p>'
    page = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>{html.escape(site_title)}</title>
  <style>
    :root {{ --bg:#0f172a; --card:#1e293b; --text:#f1f5f9; --muted:#94a3b8; --accent:#38bdf8; --border:#334155; }}
    body {{ margin:0; font-family:system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--text); line-height:1.6; }}
    main {{ max-width:960px; margin:0 auto; padding:32px 20px; }}
    header {{ display:flex; justify-content:space-between; align-items:baseline; flex-wrap:wrap; gap:12px; margin-bottom:24px; border-bottom:1px solid var(--border); padding-bottom:16px; }}
    a {{ color:var(--accent); text-decoration:none; }}
    a:hover {{ text-decoration:underline; }}
    .grid {{ display:grid; gap:16px; }}
    .card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:18px 20px; }}
    .card h2 {{ margin:8px 0; font-size:1.15rem; }}
    .meta {{ display:flex; gap:8px; flex-wrap:wrap; }}
    .badge {{ font-size:0.78rem; padding:2px 8px; border-radius:999px; background:#0f172a; border:1px solid var(--border); color:var(--muted); }}
    .badge.score {{ color:#38bdf8; border-color:#38bdf8; font-weight:600; }}
    .summary {{ font-size:1rem; margin:8px 0 12px; }}
    .muted {{ color:var(--muted); font-size:0.85rem; }}
  </style>
</head>
<body>
  <main>
    <header>
      <div>
        <h1>{html.escape(site_title)}</h1>
        <div class="muted">更新于 {now_iso} · 共 {len(items)} 个精选仓库</div>
      </div>
      <nav class="muted"><a href="feed.json">feed.json</a> · <a href="llms.txt">llms.txt</a></nav>
    </header>
    <section class="grid">{cards_html}</section>
  </main>
</body>
</html>
"""
    (docs_dir / "index.html").write_text(page, encoding="utf-8")


def send_webhook_if_configured(items: list[dict[str, Any]], site_title: str) -> None:
    webhook_url = os.getenv("NOTIFY_WEBHOOK_URL", "").strip()
    if not webhook_url or not items:
        return
    lines = [f"{site_title} 新增 {len(items)} 个精选仓库："]
    for it in items[:8]:
        lines.append(f"- [{it['score']}/10] {it['full_name']} ({it['stars']}★): {it['summary']} {it['url']}")
    text = "\n".join(lines)
    try:
        httpx.post(webhook_url, json={"msg_type": "text", "content": {"text": text}, "text": text}, timeout=15.0)
    except httpx.HTTPError as exc:
        print(f"[WARN] Webhook notification failed: {exc}", file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--dry-run-mock", action="store_true", help="使用本地内置样例数据离线自检，不访问外网")
    args = parser.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    data_dir = ROOT / "data"
    docs_dir = ROOT / "docs"
    seen_path = data_dir / "seen.json"
    seen = prune_seen(load_seen(seen_path), int(cfg["output"].get("seen_ttl_days", 90)))

    if args.dry_run_mock:
        candidates = [
            RepoCandidate(
                full_name="demo-org/mock-mcp-toolkit",
                url="https://github.com/demo-org/mock-mcp-toolkit",
                description="Container-isolated MCP server runner and CLI toolkit",
                language="Python",
                stars=1250,
                license_spdx="Apache-2.0",
                topics=["mcp", "docker", "cli"],
                source="search_api",
                readme_excerpt="Provides a standardized MCP server with Docker isolation and CLI interface.",
            )
        ]
    else:
        candidates = []
        with httpx.Client(timeout=20.0) as client:
            if cfg["sources"]["trending"].get("enabled", True):
                candidates.extend(
                    fetch_trending(
                        client,
                        cfg["sources"]["trending"].get("languages", [""]),
                        cfg["sources"]["trending"].get("since", "daily"),
                    )
                )
            if cfg["sources"]["search_api"].get("enabled", True):
                candidates.extend(
                    fetch_search_api(
                        client,
                        cfg["sources"]["search_api"].get("queries", []),
                        int(cfg["sources"]["search_api"].get("pushed_within_days", 14)),
                        int(cfg["sources"]["search_api"].get("per_query_limit", 15)),
                    )
                )

    # 合并本轮重复项 + 过滤历史 seen.json
    unique_map: dict[str, RepoCandidate] = {}
    for repo in candidates:
        if repo.full_name not in seen and repo.full_name not in unique_map:
            unique_map[repo.full_name] = repo

    prefilter_rules = cfg["prefilter"]
    max_to_llm = int(prefilter_rules.get("max_items_to_llm", 12))
    max_readme = int(prefilter_rules.get("max_readme_chars", 4000))
    focus_criteria = cfg["llm_filter"].get("focus_criteria", "")
    min_score = int(cfg["llm_filter"].get("min_score", 7))

    new_evaluated: list[dict[str, Any]] = []
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    with httpx.Client(timeout=20.0) as client:
        for repo in list(unique_map.values()):
            if len(new_evaluated) >= max_to_llm:
                break
            if not args.dry_run_mock:
                enrich_metadata_and_readme(client, repo, max_readme)
            if not passes_prefilter(repo, prefilter_rules):
                seen[repo.full_name] = {"last_seen": now_iso, "status": "prefiltered"}
                continue

            ev = evaluate_repo_with_llm(repo, focus_criteria)
            seen[repo.full_name] = {"last_seen": now_iso, "status": "evaluated", "score": ev["score"]}
            if ev["score"] >= min_score:
                record = EvaluatedRepo(
                    full_name=repo.full_name,
                    url=repo.url,
                    stars=repo.stars,
                    language=repo.language,
                    license_spdx=repo.license_spdx,
                    source=repo.source,
                    score=ev["score"],
                    summary=ev["summary"],
                    architecture_fit=ev["architecture_fit"],
                    has_mcp_or_api=ev["has_mcp_or_api"],
                    license_note=ev["license_note"],
                    integration_idea=ev["integration_idea"],
                    evaluated_at=now_iso,
                ).to_dict()
                new_evaluated.append(record)

    # 合并历史 latest.json，按时间倒序保留最新 N 条
    existing_items: list[dict[str, Any]] = []
    latest_path = data_dir / "latest.json"
    if latest_path.exists():
        try:
            existing_items = json.loads(latest_path.read_text(encoding="utf-8")).get("items", [])
        except json.JSONDecodeError:
            existing_items = []

    merged = new_evaluated + [x for x in existing_items if x["full_name"] not in {y["full_name"] for y in new_evaluated}]
    merged = merged[: int(cfg["output"].get("max_latest_items", 30))]

    save_seen(seen_path, seen)
    render_outputs(merged, cfg["output"].get("site_title", "GitHub 开源雷达精选"), data_dir, docs_dir)
    if not args.dry_run_mock:
        send_webhook_if_configured(new_evaluated, cfg["output"].get("site_title", "GitHub 开源雷达精选"))

    print(f"[OK] Candidates={len(unique_map)}, NewlySelected={len(new_evaluated)}, TotalPublished={len(merged)}")


if __name__ == "__main__":
    main()
