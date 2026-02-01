from __future__ import annotations

from typing import Any, Dict

from ..model import EvidencePack


def run(context: Dict[str, Any], rule_cfg: Dict[str, Any], evidence: EvidencePack) -> Dict[str, Any]:
    pages = (context.get("snapshot") or {}).get("pages") or []
    if not pages:
        return {"status": "TODO", "score": 0.0, "rationale": "未获取到页面快照（snapshot pages 为空）。", "fixspec": "请检查 base_url/采样路径，或开启渲染抓取。"}

    min_chars = int(rule_cfg.get("thresholds", {}).get("min_chars", 40))
    max_chars = int(rule_cfg.get("thresholds", {}).get("max_chars", 160))
    meta = (context.get("meta") or {})
    brand = meta.get("site_name") or meta.get("brand") or "<BRAND>"

    key_blocks = pages[0].get("key_blocks") or []
    evidence.extracts["key_blocks_sample"] = key_blocks[:10]

    candidates = []
    for b in key_blocks:
        if b.get("tag") != "p":
            continue
        t = b.get("text", "")
        if min_chars <= len(t) <= max_chars and (brand.lower() in t.lower()):
            candidates.append(t)

    if candidates:
        evidence.metrics["fraggle_candidates"] = len(candidates)
        evidence.extracts["fraggle_example"] = candidates[0]
        return {
            "status": "PASS",
            "score": 1.0,
            "rationale": "在页面顶部区域检测到定义型摘要段落（Fraggle）。",
            "fixspec": "保持 Fraggle 紧跟在 H1/H2 后；确保包含：1) 是什么（类别/定义） 2) 面向谁 3) 核心价值 4) 至少一个可验证事实（数字/范围/约束/时间），并链接到权威说明页。",
        }

    # If no brand mention, still accept a short summary as WARN if it exists
    for b in key_blocks:
        if b.get("tag") == "p":
            t = b.get("text", "")
            if min_chars <= len(t) <= max_chars:
                evidence.extracts["short_para_example"] = t
                return {
                    "status": "WARN",
                    "score": 0.6,
                    "rationale": "顶部区域存在短段落，但不像“品牌 + 类别 + 受众 + 可验证事实”的清晰定义摘要（Fraggle）。",
                    "fixspec": "在 H1/H2 之后紧跟插入 1–2 句定义块（Fraggle），必须包含：品牌名 + 类别/一句话定义 + 目标受众 + 至少一个可验证事实，并链接到权威说明页。",
                    "patch_plan": [{"type": "content_block", "target": "hero_after_h1_h2", "action": "insert_fraggle"}],
                }

    return {
        "status": "FAIL",
        "score": 0.0,
        "rationale": "在 H1/H2 后的前 10% 内容中未找到简洁的定义型摘要（Fraggle）。",
        "fixspec": "在 H1/H2 之后补充 1–2 句 Fraggle（定义块）。示例：'<BRAND> 是一个面向 <TARGET USER> 的 <CATEGORY>，用于 <KEY BENEFIT>…' 并补充至少一个可验证事实（数字/范围/约束/时间），以及指向权威说明页的链接。",
        "patch_plan": [{"type": "content_block", "target": "hero_after_h1_h2", "action": "insert_fraggle"}],
    }
