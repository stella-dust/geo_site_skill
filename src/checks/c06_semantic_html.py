from __future__ import annotations

from typing import Any, Dict

from ..model import EvidencePack


def run(context: Dict[str, Any], rule_cfg: Dict[str, Any], evidence: EvidencePack) -> Dict[str, Any]:
    pages = (context.get("snapshot") or {}).get("pages") or []
    if not pages:
        return {"status": "TODO", "score": 0.0, "rationale": "未获取到页面快照（snapshot pages 为空）。", "fixspec": "请检查 base_url/采样路径。"}

    outline = pages[0].get("headings_outline") or []
    evidence.extracts["headings_outline"] = outline[:40]

    h1_count = sum(1 for h in outline if h.get("level") == 1)
    jumps = 0
    prev = None
    for h in outline:
        lvl = h.get("level")
        if prev is not None and lvl is not None and lvl - prev > 1:
            jumps += 1
        if lvl is not None:
            prev = lvl

    evidence.metrics["h1_count"] = h1_count
    evidence.metrics["heading_jumps"] = jumps

    max_h1 = int(rule_cfg.get("thresholds", {}).get("max_h1", 1))
    max_jumps = int(rule_cfg.get("thresholds", {}).get("max_heading_jumps", 2))

    if h1_count <= max_h1 and jumps <= max_jumps:
        return {
            "status": "PASS",
            "score": 1.0,
            "rationale": "标题层级结构对机器解析较友好。",
            "fixspec": "保持每页仅 1 个 H1；避免跳级（例如 H2 直接到 H4）；列表用 ul/ol；表格表头用 th，提升可抽取性。",
        }

    return {
        "status": "WARN" if h1_count > 0 else "FAIL",
        "score": 0.5 if h1_count > 0 else 0.0,
        "rationale": "标题结构可能干扰解析（多 H1 或层级跳跃）。",
        "fixspec": "确保每页只有 1 个 H1；调整 H2/H3 的嵌套避免跳级；列表用 ul/ol，表格用 th 表头。",
        "patch_plan": [{"type": "html_semantics", "target": "templates/components", "action": "fix_heading_hierarchy"}],
    }
