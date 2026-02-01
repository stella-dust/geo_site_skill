from __future__ import annotations

import re
from typing import Any, Dict

from ..model import EvidencePack

NUM_RE = re.compile(r"(?<![A-Za-z])(\d{1,3}(?:[,\d]{0,12})?(?:\.\d+)?)(?![A-Za-z])")
ZERO_STAT_RE = re.compile(r"\b0\s*(?:M\+|B\+|\+|%|\$)\b|\$0B\+\b", re.IGNORECASE)

def run(context: Dict[str, Any], rule_cfg: Dict[str, Any], evidence: EvidencePack) -> Dict[str, Any]:
    pages = (context.get("snapshot") or {}).get("pages") or []
    if not pages:
        return {"status": "TODO", "score": 0.0, "rationale": "未获取到页面快照（snapshot pages 为空）。", "fixspec": "请检查 base_url/采样路径，或开启渲染抓取。"}

    blocks = pages[0].get("visible_blocks") or []
    sample = blocks[:80]
    text = " ".join(b.get("text","") for b in sample)
    evidence.extracts["visible_text_sample"] = text[:2000]

    words = re.findall(r"[A-Za-z0-9%$]+", text)
    nums = NUM_RE.findall(text)
    facts_per_200w = 0.0
    if words:
        facts_per_200w = (len(nums) / max(1, len(words))) * 200.0

    evidence.metrics["facts_per_200w"] = round(facts_per_200w, 2)
    evidence.metrics["num_count"] = len(nums)
    evidence.metrics["word_count"] = len(words)

    anomalies = []
    for m in ZERO_STAT_RE.finditer(text):
        anomalies.append({"type": "suspected_placeholder_or_bad_extract", "match": m.group(0)})
    if anomalies:
        evidence.anomalies.extend(anomalies)

    threshold = float(rule_cfg.get("thresholds", {}).get("min_facts_per_200w", 4))

    if facts_per_200w >= threshold and not anomalies:
        return {
            "status": "PASS",
            "score": 1.0,
            "rationale": "事实密度达到阈值，且未发现明显的占位符/异常抽取信号。",
            "fixspec": "在关键主张附近保持较高比例的可验证事实（数字/范围/单位/时间），并确保能链接到权威来源页。",
        }

    if anomalies:
        return {
            "status": "WARN",
            "score": 0.5,
            "rationale": "检测到疑似动态占位符（例如 '0+'/'$0B+' 等），可能导致机器抽取失败或误判。",
            "fixspec": "确保关键数据在服务端渲染/静态 HTML 中有兜底值；避免在初始 HTML 中出现 '0' 占位符。",
            "patch_plan": [{"type": "rendering", "target": "stats_cards", "action": "add_ssr_fallback_for_numbers"}],
        }

    return {
        "status": "WARN" if facts_per_200w > 0 else "FAIL",
        "score": 0.6 if facts_per_200w > 0 else 0.0,
        "rationale": "事实密度低于阈值；页面可能偏口号/营销，导致 GEO 场景下难以被引用与归因。",
        "fixspec": "在主要主张附近补充可验证事实（数字、范围、单位、时间、约束条件），并链接到权威说明页（定价/FAQ/合规/安全/隐私等）。",
        "patch_plan": [{"type": "content", "target": "hero_and_key_sections", "action": "add_fact_snippets"}],
    }
