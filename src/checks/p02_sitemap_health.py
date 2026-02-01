from __future__ import annotations

import re
from typing import Any, Dict

from ..model import EvidencePack

def run(context: Dict[str, Any], rule_cfg: Dict[str, Any], evidence: EvidencePack) -> Dict[str, Any]:
    sitemap = (context.get("snapshot") or {}).get("sitemap") or (context.get("repo") or {}).get("sitemap")
    if not sitemap:
        return {
            "status": "WARN",
            "score": 0.3,
            "rationale": "No sitemap fetched (best-effort).",
            "fixspec": "Expose sitemap_index.xml and declare it in robots.txt. Ensure it returns HTTP 200 and valid XML.",
        }

    status = sitemap.get("status")
    xml = sitemap.get("xml","") or ""
    evidence.metrics["sitemap_status"] = status
    evidence.extracts["sitemap_head"] = xml[:1200]

    must_200 = bool(rule_cfg.get("thresholds", {}).get("must_be_http_200", True))
    is_xmlish = ("<urlset" in xml) or ("<sitemapindex" in xml)

    if must_200 and status != 200:
        return {
            "status": "FAIL",
            "score": 0.0,
            "rationale": f"Sitemap not healthy: HTTP {status}.",
            "fixspec": "Fix sitemap endpoint to return 200 with valid XML. This impacts SEO indexing and GEO discovery.",
            "patch_plan": [{"type": "infra", "target": "sitemap_endpoint", "action": "fix_http_status_and_xml"}],
        }

    if not is_xmlish:
        return {
            "status": "WARN",
            "score": 0.4,
            "rationale": "Sitemap fetched but content doesn't look like urlset/sitemapindex.",
            "fixspec": "Ensure sitemap is valid XML with urlset/sitemapindex and includes lastmod where possible.",
        }

    return {
        "status": "PASS",
        "score": 1.0,
        "rationale": "Sitemap appears accessible and XML-like in sampled fetch.",
        "fixspec": "Include key pages and lastmod; keep locale-specific indexes consistent.",
    }
