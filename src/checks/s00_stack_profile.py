from __future__ import annotations

from typing import Any, Dict

from ..model import EvidencePack


def run(context: Dict[str, Any], rule_cfg: Dict[str, Any], evidence: EvidencePack) -> Dict[str, Any]:
    meta = context.get("meta") or {}
    stack = meta.get("stack") or {}

    evidence.metrics["stack_id"] = stack.get("id")
    evidence.extracts["stack_signals"] = stack.get("signals")

    if stack.get("id") in (None, "unknown"):
        return {
            "status": "WARN",
            "score": 0.6,
            "rationale": "未能可靠识别源码技术栈，因此未启用技术栈定制化检查项。",
            "fixspec": "请提供本地 repo_path（源码目录），以启用技术栈识别与对应的定制化检查维度。",
        }

    return {
        "status": "PASS",
        "score": 1.0,
        "rationale": f"已识别技术栈：{stack.get('id')}",
        "fixspec": "无需处理。后续会根据该技术栈自动追加对应的检查维度。",
    }
