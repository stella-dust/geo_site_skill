from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

from .orchestrator import run_audit


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="geo_audit", description="GEO site audit skill (snapshot + repo + offsite)")
    sub = p.add_subparsers(dest="cmd", required=True)

    audit = sub.add_parser("audit", help="Run GEO audit")
    audit.add_argument("--base-url", required=True, help="Base URL, e.g. https://www.worldfirst.com/uk/")
    audit.add_argument("--repo-path", default=None, help="Local repo path (optional)")
    audit.add_argument("--targets", default=None, help="targets YAML path (optional)")
    audit.add_argument("--ruleset", default="geo10,geoplus", help="Comma-separated rulesets: geo10,geoplus")
    audit.add_argument("--out-dir", default=None, help="Output directory (default: project_root/output)")
    audit.add_argument("--sample-pages", type=int, default=6, help="Max sampled pages from seed paths")
    audit.add_argument("--snapshot-only", action="store_true", help="Only run snapshot lane (no repo)")
    audit.add_argument("--render-js", action="store_true", help="Enable JS rendering snapshot (requires playwright)")
    return p


def main(argv: List[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.cmd == "audit":
        rulesets = [x.strip() for x in args.ruleset.split(",") if x.strip()]
        report_path = run_audit(
            base_url=args.base_url,
            repo_path=args.repo_path,
            targets_cfg_path=args.targets,
            rulesets=rulesets,
            out_dir=args.out_dir,
            sample_pages=args.sample_pages,
            snapshot_only=args.snapshot_only,
            render_js=args.render_js,
        )
        # Avoid Windows console encoding issues (cp1252) with Chinese filenames
        try:
            print(f"[geo_site] audit complete -> {report_path}")
        except UnicodeEncodeError:
            print("[geo_site] audit complete")


if __name__ == "__main__":
    main()
