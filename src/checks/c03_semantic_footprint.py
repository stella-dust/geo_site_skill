from __future__ import annotations

import re
from typing import Any, Dict

from ..model import EvidencePack

Q_RE = re.compile(r"\?|？")

def run(context: Dict[str, Any], rule_cfg: Dict[str, Any], evidence: EvidencePack) -> Dict[str, Any]:
    pages = (context.get("snapshot") or {}).get("pages") or []
    if not pages:
        return {"status": "TODO", "score": 0.0, "rationale": "未获取到页面快照（snapshot pages 为空）。", "fixspec": "请检查 base_url/采样路径。"}

    blocks = pages[0].get("visible_blocks") or []
    questions = [b for b in blocks if Q_RE.search(b.get("text",""))]
    evidence.metrics["question_like_blocks"] = len(questions)
    evidence.extracts["question_samples"] = [q.get("text","") for q in questions[:10]]

    # JSON-LD check
    schema_inventory = (context.get("repo") or {}).get("schema_inventory") or []
    has_faq_schema = any("FAQPage" in (s.get("raw","")) for s in schema_inventory)
    evidence.metrics["has_faq_schema"] = bool(has_faq_schema)

    min_q = int(rule_cfg.get("thresholds", {}).get("min_faq_questions", 6))
    if has_faq_schema or len(questions) >= min_q:
        return {
            "status": "PASS" if has_faq_schema else "WARN",
            "score": 1.0 if has_faq_schema else 0.75,
            "rationale": "检测到 FAQ/主题簇信号（问题列表与/或 FAQPage schema）。",
            "fixspec": "保持 8–12 条 FAQ 覆盖 fan-out 子查询（定价/费用、覆盖范围、速度、合规、适用条件、安全等）；使用语义 HTML，并配套 FAQPage JSON-LD。",
        }

    return {
        "status": "FAIL",
        "score": 0.0,
        "rationale": "未检测到强 FAQ/主题簇板块；fan-out 查询可能无法召回该页面。",
        "fixspec": "新增 FAQ 板块（8–12 组 Q&A），并实现 FAQPage JSON-LD；确保问答简短、事实化、直接回答常见子问题。",
        "patch_plan": [{"type": "content_block", "target": "near_bottom_or_help_section", "action": "add_faq_cluster"}],
    }
