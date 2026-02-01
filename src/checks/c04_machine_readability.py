from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from ..model import EvidencePack

NUM_RE = re.compile(r"(?<![A-Za-z])(\d{1,3}(?:[,\d]{0,12})?(?:\.\d+)?)(?![A-Za-z])")

def _nums(s: str) -> List[str]:
    return NUM_RE.findall(s or "")

def run(context: Dict[str, Any], rule_cfg: Dict[str, Any], evidence: EvidencePack) -> Dict[str, Any]:
    snap = context.get("snapshot") or {}
    pages = snap.get("pages") or []
    if not pages:
        return {"status": "TODO", "score": 0.0, "rationale": "No snapshot pages available.", "fixspec": ""}

    # Need rendered_html to compare; otherwise TODO
    page0 = pages[0]
    rendered = page0.get("rendered_html")
    raw = page0.get("raw_html")

    if not rendered:
        reason = page0.get("render_error") or "render_js_disabled"
        evidence.metrics["render_status"] = reason
        return {
            "status": "TODO",
            "score": 0.0,
            "rationale": f"当前未获得 JS 渲染后的快照（{reason}），无法验证 raw HTML 与渲染后可见内容是否存在关键差异。",
            "fixspec": "请启用 --render-js（需要 playwright），或接入浏览器快照能力（MCP/Browser）。然后对比 raw 与 rendered，确保关键事实/定义在 raw HTML 中也有静态兜底。",
            "patch_plan": [{"type": "tooling", "target": "snapshot_lane", "action": "enable_js_render"}],
        }

    raw_nums = _nums(raw)
    rend_nums = _nums(rendered)
    # Simple mismatch heuristic: count numbers that appear in rendered but not in raw
    missing_in_raw = [n for n in rend_nums if n not in set(raw_nums)]
    evidence.metrics["raw_num_count"] = len(raw_nums)
    evidence.metrics["rendered_num_count"] = len(rend_nums)
    evidence.metrics["missing_in_raw_count"] = len(missing_in_raw)
    evidence.extracts["missing_in_raw_sample"] = missing_in_raw[:20]

    max_mismatch = int(rule_cfg.get("thresholds", {}).get("max_stat_mismatch", 2))
    if len(missing_in_raw) <= max_mismatch:
        return {
            "status": "PASS",
            "score": 1.0,
            "rationale": "Raw vs rendered numeric content mismatch is within tolerance.",
            "fixspec": "Keep critical facts server-rendered or ensure static HTML fallback. Avoid placeholder numbers in initial HTML.",
        }

    return {
        "status": "WARN",
        "score": 0.5,
        "rationale": "Significant difference between raw HTML and rendered visible content; crawlers that don't execute JS may miss key facts.",
        "fixspec": "Server-render or inject static fallback for key stats/definitions. Ensure raw HTML contains the same critical facts as rendered view.",
        "patch_plan": [{"type": "rendering", "target": "critical_content", "action": "add_static_fallback"}],
    }
