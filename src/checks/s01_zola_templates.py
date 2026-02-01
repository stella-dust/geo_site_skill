from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from ..model import EvidencePack


def run(context: Dict[str, Any], rule_cfg: Dict[str, Any], evidence: EvidencePack) -> Dict[str, Any]:
    meta = context.get("meta") or {}
    repo_path = meta.get("repo_path")
    if not repo_path:
        return {"status": "TODO", "score": 0.0, "rationale": "未提供 repo_path（本地源码目录）", "fixspec": "请补充 --repo-path，才能做技术栈相关检查"}

    root = Path(repo_path)
    if not (root / "config.toml").exists():
        return {"status": "TODO", "score": 0.0, "rationale": "未发现 Zola 的 config.toml", "fixspec": "该 repo 不是 Zola 项目（跳过本条栈定制检查）"}

    evidence.metrics["has_templates"] = (root / "templates").exists()
    evidence.metrics["has_content"] = (root / "content").exists()

    return {
        "status": "PASS",
        "score": 1.0,
        "rationale": "已识别为 Zola 项目。建议通过 templates 与 markdown frontmatter 保证 meta/结构化数据稳定输出。",
        "fixspec": "若需要修复 GEO 问题，优先改 templates/ 或 content/ 的 frontmatter，而不是改 public/ 生成产物。",
    }
