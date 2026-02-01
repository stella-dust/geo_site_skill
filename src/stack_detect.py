from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple


@dataclass
class StackProfile:
    id: str  # e.g. nextjs|zola|vite|astro|static
    signals: Dict[str, str]


def detect_stack(repo_path: str | None) -> StackProfile:
    """Best-effort tech stack detection from local repo.

    Design goals:
    - No site-specific assumptions.
    - Conservative: if uncertain, return 'static'.
    - Provide signals to include in report & to enable stack-specific checks.
    """
    if not repo_path:
        return StackProfile(id="unknown", signals={"repo": "none"})

    root = Path(repo_path)
    signals: Dict[str, str] = {"repo": str(root)}

    # Zola
    if (root / "config.toml").exists() and (root / "content").exists():
        signals["zola"] = "config.toml + content/"
        return StackProfile(id="zola", signals=signals)

    # Node ecosystem
    pkg = root / "package.json"
    if pkg.exists():
        try:
            data = json.loads(pkg.read_text(encoding="utf-8"))
        except Exception:
            data = {}
        deps = (data.get("dependencies") or {}) | (data.get("devDependencies") or {})
        if "next" in deps:
            signals["node"] = "package.json"
            signals["next"] = f"next@{deps.get('next')}"
            return StackProfile(id="nextjs", signals=signals)
        if "astro" in deps:
            signals["node"] = "package.json"
            signals["astro"] = f"astro@{deps.get('astro')}"
            return StackProfile(id="astro", signals=signals)
        if "vite" in deps or any((root / f"vite.config.{ext}").exists() for ext in ["js", "ts", "mjs", "cjs"]):
            signals["node"] = "package.json"
            signals["vite"] = f"vite@{deps.get('vite','?')}"
            return StackProfile(id="vite", signals=signals)

    # Generic static
    if any((root / f"index.{ext}").exists() for ext in ["html", "htm"]):
        signals["static"] = "index.html"
        return StackProfile(id="static", signals=signals)

    return StackProfile(id="static", signals=signals)


def stack_rulesets(profile: StackProfile) -> List[str]:
    """Return extra ruleset names to load (in addition to geo10/geoplus)."""
    cfg_dir = Path(__file__).resolve().parent.parent / "config"

    def _has_ruleset(name: str) -> bool:
        return (cfg_dir / f"rules.{name}.yaml").exists()

    rs: List[str] = []
    # Always include stack_base so the report records what we detected.
    if profile.id != "unknown" and _has_ruleset("stack_base"):
        rs.append("stack_base")

    if profile.id == "nextjs" and _has_ruleset("stack_nextjs"):
        rs.append("stack_nextjs")
    if profile.id == "zola" and _has_ruleset("stack_zola"):
        rs.append("stack_zola")
    if profile.id == "astro" and _has_ruleset("stack_astro"):
        rs.append("stack_astro")
    if profile.id == "vite" and _has_ruleset("stack_vite"):
        rs.append("stack_vite")
    return rs
