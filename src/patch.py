from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional


def write_patch_file(out_dir: Path, rel_path: str, content: str) -> Path:
    p = out_dir / "patches" / rel_path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return p


def make_fraggle_suggestion(brand: str, page_type: str, locale: str, h1: str, h2: str) -> str:
    # Best-effort template (agent should rewrite with real facts)
    if locale.lower() == "uk":
        return (f"**Fraggle（建议草案）**\\n"
                f"{brand} helps UK businesses send and receive international payments with multi-currency accounts and FX tools. "
                f"Add a 1–2 sentence definition right after the H1/H2, and include at least one verifiable fact (currencies/regions/time).\\n")
    return (f"**Fraggle（建议草案）**\\n"
            f"{brand} is a business payments platform. Place a concise definition after H1/H2 and include a verifiable fact.\\n")


def make_llms_txt_skeleton(site_name: str, locale: str, links: List[str]) -> str:
    lines = []
    lines.append(f"# {site_name} — llms.txt")
    lines.append("")
    lines.append(f"- Locale: {locale}")
    lines.append("- Purpose: LLM/RAG fast lane to core, authoritative pages.")
    lines.append("")
    lines.append("## Core pages")
    for u in links[:10]:
        lines.append(f"- {u}")
    lines.append("")
    lines.append("## Pricing & Fees")
    lines.append("- (TODO) Add stable pricing/fees page(s)")
    lines.append("")
    lines.append("## Regulation & Compliance")
    lines.append("- (TODO) Add UK regulation/licensing and security pages")
    lines.append("")
    lines.append("## Help Center / FAQ")
    lines.append("- (TODO) Add top help center entries")
    lines.append("")
    return "\n".join(lines)
