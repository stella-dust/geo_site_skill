from __future__ import annotations

import re
from typing import Any, Dict

from ..model import EvidencePack

LEGAL_RE = re.compile(r"\b(Ltd|Limited|Inc\.?|LLC)\b", re.IGNORECASE)

def run(context: Dict[str, Any], rule_cfg: Dict[str, Any], evidence: EvidencePack) -> Dict[str, Any]:
    pages = (context.get("snapshot") or {}).get("pages") or []
    if not pages:
        return {"status": "TODO", "score": 0.0, "rationale": "未获取到页面快照（snapshot pages 为空）。", "fixspec": "请检查 base_url/采样路径，或开启渲染抓取。"}

    blocks = pages[0].get("visible_blocks") or []
    text = " ".join(b.get("text","") for b in blocks[:120])
    meta = (context.get("meta") or {})
    brand = (meta.get("site_name") or meta.get("brand") or "").strip()
    has_brand = (brand.lower() in text.lower()) if brand else False
    has_legal = bool(LEGAL_RE.search(text))

    evidence.metrics["mentions_brand"] = has_brand
    evidence.metrics["mentions_legal_entity_keyword"] = has_legal

    if has_brand and has_legal:
        return {
            "status": "PASS",
            "score": 1.0,
            "rationale": "在采样内容中检测到品牌名与法律实体/公司主体相关标记；更深入的一致性校验需要更多页面与 repo 映射。",
            "fixspec": "提取并固化一份实体信息字典（品牌名、法律实体、地址、服务范围、联系方式），并确保在 footer/about/privacy/product 等页面一致呈现。",
        }

    return {
        "status": "WARN",
        "score": 0.5 if has_brand else 0.2,
        "rationale": "在采样可见内容中未能可靠检测到法律实体/NAP 等字段；跨页面一致性校验需要更多页面覆盖与 repo 对应关系。",
        "fixspec": "建立一份实体信息字典（品牌名、法律实体、地址、服务范围、联系方式），并确保在全站（footer/legal/privacy/about 等）一致渲染与复用。",
        "patch_plan": [{"type": "content", "target": "footer_legal_pages", "action": "standardize_entity_fields"}],
    }
