from __future__ import annotations

import json
from typing import Any, Dict

from ..model import EvidencePack

def run(context: Dict[str, Any], rule_cfg: Dict[str, Any], evidence: EvidencePack) -> Dict[str, Any]:
    inv = (context.get("repo") or {}).get("schema_inventory") or []
    offsite = (context.get("offsite") or {}).get("serp_summary") or {}
    evidence.extracts["offsite_summary"] = offsite

    sameas_count = 0
    for s in inv:
        raw = s.get("raw","")
        if "sameAs" in raw:
            sameas_count += 1

    evidence.metrics["sameAs_blocks"] = sameas_count
    min_sameas = int(rule_cfg.get("thresholds", {}).get("min_sameas", 2))

    if sameas_count >= min_sameas:
        status = "PASS"
        score = 1.0
        rationale = "在 JSON-LD 中检测到 sameAs 关联（站点具备一定实体权威指向）。"
        fixspec = "确保 sameAs 指向权威/官方资料（官网社媒、Wikipedia、公司注册信息等，如适用）。同时建立/强化“合规与监管 / 安全”页面并相互链接。"
    else:
        status = "WARN"
        score = 0.4
        rationale = "实体权威关联偏弱（sameAs 缺失或稀疏）；v0.1 尚未实现站外权威验证。"
        fixspec = "补齐 Organization schema 的 sameAs；创建/强化权威页面（合规/监管、安全、隐私、条款等）；站外验证（SERP/知识图谱/媒体提及）输出为待办。"

    patch_plan = [{"type": "schema", "target": "organization_jsonld", "action": "add_sameAs_and_authority_links"}] if status != "PASS" else []
    backlog = context.get("meta", {}).setdefault("backlog", [])

    return {"status": status, "score": score, "rationale": rationale, "fixspec": fixspec, "patch_plan": patch_plan}
