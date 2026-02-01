from __future__ import annotations

import re
from typing import Any, Dict

from ..model import EvidencePack

LINK_RE = re.compile(r"https?://\S+")
H2_RE = re.compile(r"^##\s+\S+", re.MULTILINE)

def _quality_level(text: str) -> int:
    if not text:
        return 0
    links = LINK_RE.findall(text)
    h2s = H2_RE.findall(text)
    if len(links) >= 8 and len(h2s) >= 4:
        return 3
    if len(links) >= 4 and len(h2s) >= 2:
        return 2
    if len(links) >= 1:
        return 1
    return 0

def run(context: Dict[str, Any], rule_cfg: Dict[str, Any], evidence: EvidencePack) -> Dict[str, Any]:
    llms_obj = (context.get("snapshot") or {}).get("llms_txt") or (context.get("repo") or {}).get("llms_txt")
    if isinstance(llms_obj, dict):
        status = llms_obj.get("status")
        ct = (llms_obj.get("content_type") or "").lower()
        llms = llms_obj.get("text") or ""
        evidence.metrics["llms_status"] = status
        evidence.metrics["llms_content_type"] = ct
        # If endpoint isn't 200 or doesn't look like plain text, treat as missing.
        if status != 200 or (ct and ("text/plain" not in ct and "text/markdown" not in ct)):
            llms = ""
    else:
        llms = llms_obj or ""

    evidence.extracts["llms_head"] = llms[:1500]
    q = _quality_level(llms)
    evidence.metrics["quality_level"] = q
    min_q = int(rule_cfg.get("thresholds", {}).get("min_quality_level", 2))

    if q >= min_q:
        return {
            "status": "PASS",
            "score": 1.0,
            "rationale": f"已检测到 llms.txt，质量等级={q}。",
            "fixspec": "保持 llms.txt 按主题分组、按语言/地区区分。优先链接到稳定且权威的页面，避免 portal/login 等不可抓取页面。",
        }

    if q == 0:
        return {
            "status": "FAIL",
            "score": 0.0,
            "rationale": "未检测到 llms.txt（缺失或为空，或返回非 text/plain/text/markdown）。",
            "fixspec": "在站点根路径部署 /llms.txt，并按主题分组链接到权威页面（产品/方案、定价与费用、合规与监管、帮助中心/FAQ、安全、隐私与条款）。",
            "patch_plan": [{"type": "file", "target": "/llms.txt", "action": "create_llms_txt"}],
        }

    return {
        "status": "WARN",
        "score": 0.5,
        "rationale": f"已检测到 llms.txt，但质量等级较低（{q}），更像原始链接堆砌而非主题索引。",
        "fixspec": "升级 llms.txt：补充 '##' 二级主题标题；按主题分组链接；加入地区/语言版本的关键页面；尽量指向稳定、可引用、可长期维护的内容页。",
        "patch_plan": [{"type": "file", "target": "/llms.txt", "action": "upgrade_llms_txt_to_topic_index"}],
    }
