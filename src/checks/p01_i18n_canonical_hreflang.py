from __future__ import annotations

from typing import Any, Dict

from ..model import EvidencePack


def run(context: Dict[str, Any], rule_cfg: Dict[str, Any], evidence: EvidencePack) -> Dict[str, Any]:
    pages = (context.get("snapshot") or {}).get("pages") or []
    if not pages:
        return {"status": "TODO", "score": 0.0, "rationale": "未获取到页面快照（pages 为空）。", "fixspec": "请检查 base_url/采样路径。"}

    rels = pages[0].get("link_rels") or {}
    canonical = rels.get("canonical", []) or rels.get("Canonical", []) or []
    alternates = rels.get("alternate", []) or rels.get("Alternate", []) or []

    evidence.metrics["canonical_count"] = len(canonical)
    evidence.metrics["alternate_count"] = len(alternates)
    evidence.extracts["canonical_sample"] = canonical[:3]
    evidence.extracts["alternate_sample"] = alternates[:6]

    must = bool(rule_cfg.get("thresholds", {}).get("must_have_canonical", True))
    if must and not canonical:
        return {
            "status": "WARN",
            "score": 0.4,
            "rationale": "在采样页面未检测到 canonical；多语言/多地区站点可能出现重复内容与实体拆分风险。",
            "fixspec": "补充 rel=canonical 以及 hreflang alternates（含 x-default）；确保地区/语言路由不会对爬虫造成阻断或重定向陷阱。",
            "patch_plan": [{"type": "i18n", "target": "head_links", "action": "add_canonical_hreflang"}],
        }

    return {
        "status": "PASS",
        "score": 1.0,
        "rationale": "检测到 canonical/alternate 信号（best-effort）。",
        "fixspec": "确保 canonical/hreflang 在不同语言/地区版本之间一致，且不会被 IP 重定向/参数化路径破坏。",
    }
