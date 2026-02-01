from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple
from bs4 import BeautifulSoup  # type: ignore


def extract_headings_outline(html: str) -> List[Dict[str, Any]]:
    soup = BeautifulSoup(html, "lxml")
    outline = []
    for level in range(1, 7):
        for tag in soup.find_all(f"h{level}"):
            txt = _clean_text(tag.get_text(" ", strip=True))
            if txt:
                outline.append({
                    "level": level,
                    "text": txt,
                    "id": tag.get("id"),
                    "dom_path": _dom_path(tag),
                })
    # keep in DOM order by relying on find_all across levels is not ordered; instead re-scan:
    ordered = []
    for tag in soup.find_all(re.compile(r"^h[1-6]$")):
        lvl = int(tag.name[1])
        txt = _clean_text(tag.get_text(" ", strip=True))
        if txt:
            ordered.append({"level": lvl, "text": txt, "id": tag.get("id"), "dom_path": _dom_path(tag)})
    return ordered


def extract_visible_text_blocks(html: str, max_blocks: int = 120) -> List[Dict[str, Any]]:
    """
    Best-effort visible text extraction: prefer main/article, fallback to body.
    Returns blocks with dom_path and short text.
    """
    soup = BeautifulSoup(html, "lxml")
    root = soup.find("main") or soup.find("article") or soup.body or soup
    blocks = []
    for tag in root.find_all(["p", "li", "h1", "h2", "h3", "h4", "h5", "h6"]):
        txt = _clean_text(tag.get_text(" ", strip=True))
        if not txt:
            continue
        # filter nav/footer boilerplate
        if len(txt) < 8:
            continue
        blocks.append({
            "tag": tag.name,
            "text": txt,
            "dom_path": _dom_path(tag),
        })
        if len(blocks) >= max_blocks:
            break
    return blocks


def extract_key_blocks_after_h1_h2(blocks: List[Dict[str, Any]], ratio: float = 0.10) -> List[Dict[str, Any]]:
    """
    Take first X% blocks after the first H1/H2 appearance.
    """
    if not blocks:
        return []
    start = 0
    for i, b in enumerate(blocks):
        if b["tag"] in ("h1", "h2"):
            start = i
            break
    tail = blocks[start:]
    n = max(1, int(len(tail) * ratio))
    return tail[:n]


def extract_jsonld_blocks(html: str) -> List[Dict[str, Any]]:
    soup = BeautifulSoup(html, "lxml")
    out = []
    for s in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = s.get_text(strip=True) or ""
        if raw:
            out.append({"raw": raw[:20000]})
    return out


def extract_link_rels(html: str) -> Dict[str, List[str]]:
    soup = BeautifulSoup(html, "lxml")
    rels = {}
    for link in soup.find_all("link"):
        rel = (link.get("rel") or [])
        href = link.get("href")
        if not href:
            continue
        for r in rel:
            rels.setdefault(r, []).append(href)
    return rels


def _clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _dom_path(tag) -> str:
    # Rough dom path for debugging (tag names + nth-child)
    parts = []
    cur = tag
    depth = 0
    while cur is not None and getattr(cur, "name", None) and depth < 8:
        name = cur.name
        if name in ("[document]",):
            break
        idx = 1
        if cur.parent:
            sibs = [c for c in cur.parent.find_all(cur.name, recursive=False)]
            if len(sibs) > 1:
                try:
                    idx = sibs.index(cur) + 1
                except Exception:
                    idx = 1
        parts.append(f"{name}:nth-of-type({idx})")
        cur = cur.parent
        depth += 1
    return " > ".join(reversed(parts))
