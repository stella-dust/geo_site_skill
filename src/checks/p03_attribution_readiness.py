from __future__ import annotations

import re
from typing import Any, Dict

from ..model import EvidencePack

ATTR_RE = re.compile(r"\b(trusted by|as of|updated|last updated|in \d+ hours?)\b", re.IGNORECASE)

def run(context: Dict[str, Any], rule_cfg: Dict[str, Any], evidence: EvidencePack) -> Dict[str, Any]:
    pages = (context.get("snapshot") or {}).get("pages") or []
    if not pages:
        return {"status": "TODO", "score": 0.0, "rationale": "未获取到页面快照（pages 为空）。", "fixspec": "请检查 base_url/采样路径。"}

    blocks = pages[0].get("visible_blocks") or []
    sample = " ".join(b.get("text","") for b in blocks[:120])
    hits = ATTR_RE.findall(sample)
    evidence.metrics["attribution_signal_hits"] = len(hits)
    evidence.extracts["signal_snippets"] = [b.get("text","") for b in blocks[:80] if ATTR_RE.search(b.get("text",""))][:8]

    min_claims = int(rule_cfg.get("thresholds", {}).get("min_attributable_claims", 3))

    if len(hits) >= min_claims:
        return {
            "status": "PASS",
            "score": 1.0,
            "rationale": "检测到多个“可引用/可归因”信号（例如 trusted-by、updated、时间承诺等）。",
            "fixspec": "把关键主张改写为可归因表述：包含主体 + 指标 + 单位 + 时间，并链接到权威说明页；尽量通过 schema 添加 dateModified/lastUpdated。",
        }

    return {
        "status": "WARN",
        "score": 0.5 if len(hits) > 0 else 0.2,
        "rationale": "可归因信号偏弱，导致内容在 AI 回答中更难被引用（quotable）。",
        "fixspec": "补充 3–5 条可引用表述：一句话定义、覆盖范围/速度/费用模型、合规/安全承诺等；同时补充日期（last updated）并通过 schema 填写 dateModified。",
        "patch_plan": [{"type": "content", "target": "top_sections", "action": "add_attributable_claims_and_dates"}],
    }
