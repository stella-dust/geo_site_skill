from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

import requests


DEFAULT_HEADERS = {
    "User-Agent": "geo_site_skill/0.1 (+https://example.local)"
}


@dataclass
class FetchResult:
    url: str
    status_code: int
    headers: Dict[str, str]
    text: str


def fetch(url: str, timeout: int = 20) -> FetchResult:
    resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=timeout)
    return FetchResult(
        url=url,
        status_code=resp.status_code,
        headers={k: v for k, v in resp.headers.items()},
        text=resp.text if resp.text is not None else ""
    )


def fetch_robots(base_url: str) -> Optional[FetchResult]:
    root = _root_of(base_url)
    return fetch(f"{root}/robots.txt")


def fetch_llms_txt(base_url: str) -> Optional[FetchResult]:
    root = _root_of(base_url)
    return fetch(f"{root}/llms.txt")


def fetch_sitemap_index(base_url: str) -> Optional[FetchResult]:
    """Best-effort: try common sitemap locations.

    Important: do not return the first response blindly; prefer HTTP 200 and XML-ish bodies.
    Some sites return a branded HTML 404 page which would otherwise look like "fetched".
    """
    root = _root_of(base_url)
    last = None
    for p in ["/sitemap_index.xml", "/sitemap.xml"]:
        try:
            res = fetch(f"{root}{p}")
            last = res
            if res.status_code != 200:
                continue
            ct = (res.headers.get("content-type") or "").lower()
            body = (res.text or "")
            if ("xml" in ct) or ("<urlset" in body) or ("<sitemapindex" in body):
                return res
            # If 200 but not XML-ish, keep trying.
        except Exception:
            continue
    return last


def _root_of(url: str) -> str:
    # Strip path/query/fragment
    m = re.match(r"^(https?://[^/]+)", url.strip())
    return m.group(1) if m else url.strip()


def try_render_with_playwright(url: str, timeout_ms: int = 20000) -> Tuple[Optional[str], Optional[str]]:
    """
    Optional JS-rendered HTML snapshot using Playwright.
    Returns (html, error). If playwright isn't installed, returns (None, 'not_installed').
    """
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except Exception:
        return None, "playwright_not_installed"

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(url, wait_until="networkidle", timeout=timeout_ms)
            html = page.content()
            browser.close()
            return html, None
    except Exception as e:
        return None, f"render_error: {e}"
