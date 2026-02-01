from __future__ import annotations

import json
from pathlib import Path
from typing import List

from .model import AuditResult, RuleResult


def write_json(audit: AuditResult, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / "geo_report.json"
    payload = {
        "run_id": audit.run_id,
        "base_url": audit.base_url,
        "targets": audit.targets,
        "rulesets": audit.rulesets,
        "rules": [rule_to_dict(r) for r in audit.rules],
        "backlog": audit.backlog,
        "artifacts": audit.artifacts,
    }
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def write_md(audit: AuditResult, out_dir: Path, *, report_path: Path | None = None, llm_friendly: bool = False) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    p = report_path or (out_dir / "geo_report.md")

    lines: List[str] = []
    # Content should be Chinese; keep structure LLM-friendly.
    lines.append("# GEO 网站体检报告（LLM 友好）\n" if llm_friendly else "# GEO 网站体检报告\n")
    lines.append(f"- run_id: `{audit.run_id}`")
    lines.append(f"- base_url: {audit.base_url}")
    lines.append(f"- targets: {len(audit.targets)} pages")
    lines.append(f"- rulesets: {', '.join(audit.rulesets)}")
    lines.append("")

    # summary
    def _count(status: str) -> int:
        return sum(1 for r in audit.rules if r.status == status)

    lines.append("## 概览\n")

    # A compact checklist-like summary (better for multi-issue rules and quick scanning)
    lines.append("### 统计\n" if llm_friendly else "### 统计\n")
    lines.append(f"- PASS: {_count('PASS')}")
    lines.append(f"- WARN: {_count('WARN')}")
    lines.append(f"- FAIL: {_count('FAIL')}")
    lines.append(f"- TODO: {_count('TODO')}")
    lines.append("")

    lines.append("### 清单（优先按 P0→P1→P2 处理）\n" if llm_friendly else "### 清单（优先按 P0→P1→P2 处理）\n")
    for r in sorted(audit.rules, key=lambda x: (x.severity, x.status, x.id)):
        if r.status == "PASS":
            continue
        short = (r.rationale or "").strip().replace("\n", " ")
        if len(short) > 90:
            short = short[:90] + "…"
        lines.append(f"- [{r.severity}] **{r.status}** `{r.id}` {r.name} — {short}")
    lines.append("")

    if llm_friendly:
        lines.append("## 使用方式（给 Codex / Claude Code 的指令）\n")
        lines.append("1) 把每条规则当成一个任务卡片，按严重度顺序处理：P0 → P1 → P2。")
        lines.append("2) 对每个 FAIL/WARN：严格按 FixSpec 修改代码/内容，并输出可合并的 patch。")
        lines.append("3) 修改后重新运行本 skill，直到该规则变为 PASS（或给出可接受的 WARN 理由）。")
        lines.append("4) 不要编造事实：缺少证据时，明确列出需要补充的页面/字段/来源。")
        lines.append("")

    # detail
    lines.append("## 规则明细\n")
    for r in sorted(audit.rules, key=lambda x: (x.severity, x.id)):
        lines.append(f"### {r.id}｜{r.name}")
        lines.append(f"- status: **{r.status}**  ｜severity: **{r.severity}** ｜score: `{r.score:.2f}`")
        if r.rationale:
            lines.append(f"- 结论说明: {r.rationale}")

        if r.fixspec:
            lines.append("- 修改建议（FixSpec）:")
            lines.append(f"  {r.fixspec}")

        if r.evidence.metrics:
            lines.append(f"- 指标（metrics）: `{json.dumps(r.evidence.metrics, ensure_ascii=False)}`")
        if r.evidence.anomalies:
            lines.append(f"- 异常（anomalies）: `{json.dumps(r.evidence.anomalies, ensure_ascii=False)}`")

        ex = r.evidence.extracts or {}
        if ex:
            lines.append("- 证据（evidence）:")
            for k, v in list(ex.items())[:8]:
                s = str(v)
                if len(s) > 420:
                    s = s[:420] + "…"
                # Avoid accidental markdown headings/lists breaking the report
                if "\n" in s or s.lstrip().startswith("#"):
                    lines.append(f"  - {k}:\n\n```text\n{s}\n```")
                else:
                    lines.append(f"  - {k}: {s}")

        if r.patch_plan:
            lines.append(f"- patch_plan: `{json.dumps(r.patch_plan, ensure_ascii=False)}`")

        lines.append("")

    if audit.backlog:
        lines.append("## Follow-ups (manual / offsite)\n" if llm_friendly else "## 待办（站外/需人工确认）\n")
        for t in audit.backlog:
            lines.append(f"- [{t.get('owner','TODO')}] {t.get('title')}: {t.get('detail')}")
        lines.append("")

    p.write_text("\n".join(lines), encoding="utf-8")
    return p


def rule_to_dict(r: RuleResult) -> dict:
    return {
        "id": r.id,
        "name": r.name,
        "ruleset": r.ruleset,
        "status": r.status,
        "severity": r.severity,
        "score": r.score,
        "rationale": r.rationale,
        "fixspec": r.fixspec,
        "patch_plan": r.patch_plan,
        "evidence": {
            "rule_id": r.evidence.rule_id,
            "inputs": r.evidence.inputs,
            "extracts": r.evidence.extracts,
            "metrics": r.evidence.metrics,
            "anomalies": r.evidence.anomalies,
        },
    }
