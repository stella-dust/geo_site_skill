from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse


def _project_root() -> Path:
    # src/orchestrator.py -> src -> geo_site_skill -> geo_site -> 00_geo_site_skill
    return Path(__file__).resolve().parents[3]


def _resolve_out_root(out_dir: Optional[str]) -> Path:
    """Resolve output directory.

    Default: <project_root>/output (so outputs don't land inside the skill package folder).
    """
    if not out_dir:
        return _project_root() / "output"

    p = Path(out_dir)
    if p.is_absolute():
        return p

    # Relative paths are resolved against project root for predictability.
    return _project_root() / p


import yaml

from .crawl import fetch, fetch_llms_txt, fetch_robots, fetch_sitemap_index, try_render_with_playwright
from .extract import (
    extract_headings_outline,
    extract_visible_text_blocks,
    extract_key_blocks_after_h1_h2,
    extract_jsonld_blocks,
    extract_link_rels,
)
from .model import AuditResult, EvidencePack, RuleResult
from . import report as report_writer
from . import patch as patch_writer
from .stack_detect import detect_stack, stack_rulesets

# checks
from .checks import (
    c01_fraggle, c02_fact_density, c03_semantic_footprint, c04_machine_readability, c05_schema_jsonld,
    c06_semantic_html, c07_entity_authority, c08_entity_consistency, c09_robots_policy, c10_llms_txt,
    p01_i18n_canonical_hreflang, p02_sitemap_health, p03_attribution_readiness,
    s00_stack_profile, s01_nextjs_rendering, s01_zola_templates
)

CHECK_REGISTRY = {
    "c01_fraggle": c01_fraggle.run,
    "c02_fact_density": c02_fact_density.run,
    "c03_semantic_footprint": c03_semantic_footprint.run,
    "c04_machine_readability": c04_machine_readability.run,
    "c05_schema_jsonld": c05_schema_jsonld.run,
    "c06_semantic_html": c06_semantic_html.run,
    "c07_entity_authority": c07_entity_authority.run,
    "c08_entity_consistency": c08_entity_consistency.run,
    "c09_robots_policy": c09_robots_policy.run,
    "c10_llms_txt": c10_llms_txt.run,
    "p01_i18n_canonical_hreflang": p01_i18n_canonical_hreflang.run,
    "p02_sitemap_health": p02_sitemap_health.run,
    "p03_attribution_readiness": p03_attribution_readiness.run,

    # stack-specific
    "s00_stack_profile": s00_stack_profile.run,
    "s01_nextjs_rendering": s01_nextjs_rendering.run,
    "s01_zola_templates": s01_zola_templates.run,
}


def run_audit(
    base_url: str,
    repo_path: Optional[str],
    targets_cfg_path: Optional[str],
    rulesets: List[str],
    out_dir: Optional[str],
    sample_pages: int = 6,
    snapshot_only: bool = False,
    render_js: bool = False,
) -> Path:
    out_root = _resolve_out_root(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)

    run_id = _make_run_id(base_url)
    ts = time.strftime("%Y%m%d_%H%M%S")
    report_path = out_root / f"geo_report_{ts}.md"
    artifacts_dir = None

    targets_cfg = _load_targets_cfg(targets_cfg_path, base_url)

    # Fill some generic meta if not provided by targets cfg
    if isinstance(targets_cfg, dict):
        if not targets_cfg.get("site_name"):
            host = urlparse(base_url).hostname or "Site"
            targets_cfg["site_name"] = host.replace("www.", "")
        # Back-compat: expose as brand for older checks
        if not targets_cfg.get("brand"):
            targets_cfg["brand"] = targets_cfg.get("site_name")

    urls = _select_urls(targets_cfg, sample_pages=sample_pages)

    # SNAPSHOT lane (always needed)
    snapshot_bundle = snapshot_site(urls, render_js=render_js, artifacts_dir=artifacts_dir)

    # REPO lane (best-effort)
    repo_bundle = {}
    if not snapshot_only and repo_path:
        # In v0.1 we only analyze HTML we already fetched (snapshot raw/rendered).
        # You can extend here to load build outputs from repo.
        repo_bundle = repo_audit_stub(repo_path, snapshot_bundle, artifacts_dir)

    # OFFSITE lane (placeholder)
    offsite_bundle = offsite_stub(base_url)

    # Detect tech stack (for dynamic rules)
    stack = detect_stack(repo_path)

    # Load rules
    effective_rulesets = list(rulesets)
    for extra in stack_rulesets(stack):
        if extra not in effective_rulesets:
            effective_rulesets.append(extra)

    backlog_items = []
    rule_defs = []
    seen_rule_ids = set()
    loaded_rulesets = []
    for rs in effective_rulesets:
        try:
            rules = _load_ruleset(rs)
        except Exception as exc:
            backlog_items.append({
                "owner": "skill",
                "title": f"Ruleset load failed: {rs}",
                "detail": str(exc),
            })
            continue
        loaded_rulesets.append(rs)
        for rule in rules:
            rid = rule.get("id")
            if rid in seen_rule_ids:
                continue
            seen_rule_ids.add(rid)
            rule_defs.append(rule)

    audit = AuditResult(run_id=run_id, base_url=base_url, targets=urls, rulesets=loaded_rulesets)
    if backlog_items:
        audit.backlog.extend(backlog_items)

    context = {
        "snapshot": snapshot_bundle,
        "repo": repo_bundle,
        "offsite": offsite_bundle,
        "meta": {
            "base_url": base_url,
            "repo_path": repo_path,
            "out_root": str(out_root),
            "site_name": targets_cfg.get("site_name") if isinstance(targets_cfg, dict) else None,
            "locale": targets_cfg.get("locale") if isinstance(targets_cfg, dict) else None,
            "stack": {"id": stack.id, "signals": stack.signals},
        },
    }

    # Run checks
    for rule in rule_defs:
        rid = rule["id"]
        runner = CHECK_REGISTRY.get(rid)
        if not runner:
            audit.backlog.append({"owner": "skill", "title": f"Missing check implementation {rid}",
                                  "detail": "No runner found in CHECK_REGISTRY"})
            continue

        ev = EvidencePack(rule_id=rid, inputs=rule.get("inputs_needed", []))
        # Each check will pull what it needs and populate evidence.
        result = runner(context=context, rule_cfg=rule, evidence=ev)

        # Enforce evidence truncation by budget
        max_chars = int(rule.get("token_budget", {}).get("max_evidence_chars", 8000))
        ev.truncate(max_chars=max_chars)

        rr = RuleResult(
            id=rid,
            name=rule.get("name", rid),
            ruleset=rule.get("ruleset", "custom"),
            status=result.get("status", "TODO"),
            severity=rule.get("severity", "P2"),
            score=float(result.get("score", 0.0)),
            rationale=result.get("rationale", ""),
            fixspec=result.get("fixspec", ""),
            evidence=ev,
            patch_plan=result.get("patch_plan", []),
        )
        audit.rules.append(rr)

    # Optional: patch drafts
    # Write report (single markdown output)
    report_writer.write_md(audit, out_root, report_path=report_path, llm_friendly=True)

    return report_path


def snapshot_site(urls: List[str], render_js: bool, artifacts_dir: Optional[Path]) -> Dict[str, Any]:
    pages = []
    robots = None
    llms = None
    sitemap = None

    for i, url in enumerate(urls):
        fetch_error = None
        try:
            raw = fetch(url)
            raw_text = raw.text
            raw_status = raw.status_code
            raw_headers = raw.headers
        except Exception as exc:
            raw_text = ""
            raw_status = 0
            raw_headers = {}
            fetch_error = str(exc)
        rendered_html = None
        render_err = None
        if render_js:
            rendered_html, render_err = try_render_with_playwright(url)

        html_for_extract = rendered_html or raw_text
        headings = extract_headings_outline(html_for_extract)
        blocks = extract_visible_text_blocks(html_for_extract)
        key_blocks = extract_key_blocks_after_h1_h2(blocks)
        jsonld = extract_jsonld_blocks(html_for_extract)
        rels = extract_link_rels(html_for_extract)

        pages.append({
            "url": url,
            "status": raw_status,
            "headers": raw_headers,
            "raw_html": raw_text[:200000],
            "rendered_html": (rendered_html[:200000] if rendered_html else None),
            "render_error": render_err,
            "fetch_error": fetch_error,
            "headings_outline": headings,
            "visible_blocks": blocks,
            "key_blocks": key_blocks,
            "jsonld_blocks": jsonld,
            "link_rels": rels,
        })

        # Save artifacts (optional)
        if artifacts_dir is not None:
            (artifacts_dir / f"page_{i+1}.json").write_text(json.dumps(pages[-1], ensure_ascii=False, indent=2), encoding="utf-8")

    # site-wide
    try:
        rr = fetch_robots(urls[0])
        robots = {
            "url": rr.url,
            "status": rr.status_code,
            "content_type": (rr.headers.get("content-type") if rr.headers else None),
            "text": (rr.text[:200000] if rr.text else ""),
        }
    except Exception:
        robots = None

    try:
        lr = fetch_llms_txt(urls[0])
        llms = {
            "url": lr.url,
            "status": lr.status_code,
            "content_type": (lr.headers.get("content-type") if lr.headers else None),
            "text": (lr.text[:200000] if lr.text else ""),
        }
    except Exception:
        llms = None

    try:
        sitemap_res = fetch_sitemap_index(urls[0])
        sitemap = {
            "url": sitemap_res.url,
            "status": sitemap_res.status_code,
            "content_type": (sitemap_res.headers.get("content-type") if sitemap_res.headers else None),
            "xml": (sitemap_res.text[:200000] if sitemap_res.text else ""),
        }
    except Exception:
        sitemap = None

    return {
        "pages": pages,
        "robots_txt": robots,
        "llms_txt": llms,
        "sitemap": sitemap,
        "render_js": render_js,
    }


def repo_audit_stub(repo_path: str, snapshot_bundle: Dict[str, Any], artifacts_dir: Path) -> Dict[str, Any]:
    # v0.1 stub: derive schema inventory from snapshot pages.
    schema_inventory = []
    for p in snapshot_bundle.get("pages", []):
        for b in p.get("jsonld_blocks", []) or []:
            schema_inventory.append({"page": p["url"], "raw": b.get("raw", "")})
    return {
        "repo_path": repo_path,
        "schema_inventory": schema_inventory,
        "html_samples": [{"url": p["url"], "html": p.get("raw_html","")} for p in snapshot_bundle.get("pages", [])],
        "entity_fields": {},  # to be filled by checks
        "robots_txt": snapshot_bundle.get("robots_txt"),
        "llms_txt": snapshot_bundle.get("llms_txt"),
        "sitemap": snapshot_bundle.get("sitemap"),
    }


def offsite_stub(base_url: str) -> Dict[str, Any]:
    # Placeholder: in a real integration, run web search and summarize SERP.
    return {"serp_summary": {"todo": True, "note": "Integrate with web search/MCP for SERP & authority checks."}}


def _load_ruleset(rs: str) -> List[Dict[str, Any]]:
    rs = rs.lower().strip()
    cfg_dir = Path(__file__).resolve().parent.parent / "config"

    if rs == "geo10":
        path = cfg_dir / "rules.geo10.yaml"
    elif rs == "geoplus":
        path = cfg_dir / "rules.geoplus.yaml"
    elif rs == "stack_base":
        path = cfg_dir / "rules.stack_base.yaml"
    elif rs == "stack_nextjs":
        path = cfg_dir / "rules.stack_nextjs.yaml"
    elif rs == "stack_zola":
        path = cfg_dir / "rules.stack_zola.yaml"
    elif rs == "stack_astro":
        path = cfg_dir / "rules.stack_astro.yaml"
    elif rs == "stack_vite":
        path = cfg_dir / "rules.stack_vite.yaml"
    else:
        raise ValueError(f"Unknown ruleset: {rs}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    out = []
    for r in data.get("rules", []):
        r = dict(r)
        r["ruleset"] = data.get("ruleset", rs)
        out.append(r)
    return out


def _load_targets_cfg(cfg_path: Optional[str], base_url: str) -> Dict[str, Any]:
    if cfg_path:
        p = Path(cfg_path)
        return yaml.safe_load(p.read_text(encoding="utf-8"))

    # Generic fallback: cover common site types with a conservative seed list.
    # Users can provide a custom targets YAML for complex sites.
    return {
        "base_url": base_url,
        "site_name": None,
        "locale": None,
        "sampling": {
            "max_pages": 8,
            "seed_paths": [
                "/",
                "/about",
                "/pricing",
                "/products",
                "/docs",
                "/blog",
                "/faq",
                "/help",
                "/privacy",
                "/privacy-policy",
                "/terms",
                "/legal",
                "/contact",
                "/sitemap.xml",
            ],
        },
    }


def _select_urls(cfg: Dict[str, Any], sample_pages: int) -> List[str]:
    base_url = cfg.get("base_url")
    seed_paths = cfg.get("sampling", {}).get("seed_paths", ["/"])
    urls: List[str] = []

    for sp in seed_paths:
        if not sp:
            continue

        # Skip non-HTML endpoints in default sampling (e.g. sitemap.xml) unless explicitly requested
        if isinstance(sp, str) and sp.lower().endswith(".xml"):
            continue

        if sp.startswith("http"):
            urls.append(sp)
        else:
            urls.append(base_url.rstrip("/") + "/" + sp.lstrip("/"))
        if len(urls) >= sample_pages:
            break

    # Always ensure homepage is included
    if base_url and all(u.rstrip("/") != base_url.rstrip("/") for u in urls):
        urls = [base_url.rstrip("/") + "/"] + urls
        urls = urls[:sample_pages]

    return urls


def _make_run_id(base_url: str) -> str:
    h = hashlib.sha1(base_url.encode("utf-8")).hexdigest()[:8]
    ts = time.strftime("%Y%m%d_%H%M%S")
    return f"geo_{ts}_{h}"


def _generate_common_patches(audit: AuditResult, context: Dict[str, Any], out_dir: Path) -> None:
    """Generate best-effort patch drafts.

    Disabled by default. When enabled, keep it generic (no site-specific assumptions).
    """
    pages = context.get("snapshot", {}).get("pages", []) or []
    if not pages:
        return

    site_name = (context.get("meta", {}) or {}).get("site_name") or "Site"
    locale = (context.get("meta", {}) or {}).get("locale") or "default"

    h1 = ""
    h2 = ""
    for x in pages[0].get("headings_outline", [])[:6]:
        if x.get("level") == 1 and not h1:
            h1 = x.get("text", "")
        if x.get("level") == 2 and not h2:
            h2 = x.get("text", "")

    fraggle_text = patch_writer.make_fraggle_suggestion(
        brand=site_name,
        page_type="page",
        locale=locale,
        h1=h1,
        h2=h2,
    )
    patch_writer.write_patch_file(out_dir, "fraggle_suggestions.md", fraggle_text)

    links = [p.get("url") for p in pages if p.get("url")]
    llms_txt = patch_writer.make_llms_txt_skeleton(site_name, locale, links)
    patch_writer.write_patch_file(out_dir, "llms.txt", llms_txt)
