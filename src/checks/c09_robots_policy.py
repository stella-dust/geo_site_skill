from __future__ import annotations

import re
from typing import Any, Dict

from ..model import EvidencePack

SITEMAP_RE = re.compile(r"^\s*Sitemap:\s*(\S+)", re.IGNORECASE | re.MULTILINE)

def run(context: Dict[str, Any], rule_cfg: Dict[str, Any], evidence: EvidencePack) -> Dict[str, Any]:
    robots_obj = (context.get("snapshot") or {}).get("robots_txt") or (context.get("repo") or {}).get("robots_txt")
    robots_txt = robots_obj.get("text") if isinstance(robots_obj, dict) else robots_obj
    if not robots_txt:
        return {
            "status": "WARN",
            "score": 0.3,
            "rationale": "未获取到 robots.txt（snapshot 中不存在）。",
            "fixspec": "在站点根路径添加 robots.txt；声明 sitemap；并对敏感路径（portal/login/register/account 等）做策略性 allow/disallow。",
        }

    evidence.extracts["robots_head"] = robots_txt[:1200]
    sitemaps = SITEMAP_RE.findall(robots_txt)
    evidence.metrics["sitemap_count"] = len(sitemaps)

    # basic bot blocks
    blocked = []
    for bot in ["GPTBot", "OAI-SearchBot", "PerplexityBot", "ClaudeBot", "Google-Extended", "bingbot", "Applebot"]:
        ua_block = re.search(rf"User-agent:\s*{re.escape(bot)}[\s\S]*?(?:User-agent:|$)", robots_txt, flags=re.IGNORECASE)
        if ua_block and re.search(r"Disallow:\s*/", ua_block.group(0), flags=re.IGNORECASE):
            blocked.append(bot)
    evidence.metrics["blocked_bots"] = blocked

    must_have_sitemap = bool(rule_cfg.get("thresholds", {}).get("must_have_sitemap", True))
    if must_have_sitemap and not sitemaps:
        return {
            "status": "WARN",
            "score": 0.4,
            "rationale": "robots.txt 中缺少 sitemap 声明。",
            "fixspec": "补充 Sitemap: 行（多语言/多地区站点可为每个 locale 提供 sitemap）；保持公共内容可抓取，同时对敏感/登录/门户区域做 disallow。",
            "patch_plan": [{"type": "robots", "target": "/robots.txt", "action": "add_sitemap_and_disallow_sensitive_paths"}],
        }

    if blocked:
        return {
            "status": "WARN",
            "score": 0.5,
            "rationale": f"robots.txt 可能阻断了一些 AI/搜索爬虫：{', '.join(blocked)}",
            "fixspec": "请审视 bot 策略：如果你的 GEO 依赖 RAG/AI 搜索召回公共内容，就不应阻断相关爬虫对公开内容路径的访问。",
            "patch_plan": [{"type": "robots", "target": "/robots.txt", "action": "review_bot_blocks"}],
        }

    return {
        "status": "PASS",
        "score": 1.0,
        "rationale": "robots.txt 存在，包含 sitemap 声明，且未检测到明显的 bot 全量阻断。",
        "fixspec": "继续保持公共内容可抓取；仅对敏感路径（portal/login/register、账号页、参数化路径等）做精确阻断。",
    }
