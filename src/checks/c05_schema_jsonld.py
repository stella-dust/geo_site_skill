from __future__ import annotations

import json
from typing import Any, Dict, List, Set

from ..model import EvidencePack


def _parse_types(raw: str) -> Set[str]:
    types = set()
    try:
        obj = json.loads(raw)
    except Exception:
        return types

    def _walk(x: Any):
        if isinstance(x, dict):
            t = x.get("@type")
            if isinstance(t, str):
                types.add(t)
            elif isinstance(t, list):
                for it in t:
                    if isinstance(it, str):
                        types.add(it)
            for v in x.values():
                _walk(v)
        elif isinstance(x, list):
            for it in x:
                _walk(it)

    _walk(obj)
    return types


def run(context: Dict[str, Any], rule_cfg: Dict[str, Any], evidence: EvidencePack) -> Dict[str, Any]:
    inv = (context.get("repo") or {}).get("schema_inventory") or []
    if not inv:
        return {
            "status": "WARN",
            "score": 0.2,
            "rationale": "在采样页面中未检测到 JSON-LD（或未提供 repo lane）。",
            "fixspec": "全站补充 Organization/WebSite 的 JSON-LD；在 FAQ/文章/教程等页面补充 FAQPage/Article/HowTo 等页面类型 schema。",
            "patch_plan": [{"type": "schema", "target": "sitewide", "action": "add_jsonld_templates"}],
        }

    types_all: Set[str] = set()
    for s in inv:
        raw = s.get("raw","")
        types_all |= _parse_types(raw)

    evidence.metrics["schema_types"] = sorted(types_all)
    must = {"Organization", "WebSite"}
    score = 0.0
    present = len(types_all & must)
    score += present / len(must)

    status = "PASS" if present == len(must) else "WARN"
    rationale = "Detected JSON-LD types: " + ", ".join(sorted(types_all)) if types_all else "No parsable JSON-LD types found."

    fixspec = "确保全站存在 Organization & WebSite schema；包含 name/url/logo/sameAs/address/dateModified 等关键字段。Q&A 页面补 FAQPage；帮助/文章页补 Article；教程类补 HowTo。"
    if status != "PASS":
        fixspec = "补齐 Organization & WebSite JSON-LD（name/url/logo/sameAs/address/dateModified）。然后按页面类型补充 FAQPage/Article/HowTo 等 schema。"

    return {
        "status": status,
        "score": round(score, 2),
        "rationale": rationale,
        "fixspec": fixspec,
        "patch_plan": [{"type": "schema", "target": "sitewide", "action": "ensure_organization_website_jsonld"}] if status != "PASS" else [],
    }
