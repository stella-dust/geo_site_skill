from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from ..model import EvidencePack


def run(context: Dict[str, Any], rule_cfg: Dict[str, Any], evidence: EvidencePack) -> Dict[str, Any]:
    meta = context.get("meta") or {}
    repo_path = meta.get("repo_path")
    if not repo_path:
        return {"status": "TODO", "score": 0.0, "rationale": "未提供 repo_path（本地源码目录）", "fixspec": "请补充 --repo-path，才能做技术栈相关检查"}

    root = Path(repo_path)
    pkg = root / "package.json"
    if not pkg.exists():
        return {"status": "TODO", "score": 0.0, "rationale": "未发现 package.json（可能不是 Node 项目）", "fixspec": "该 repo 非 Node 项目（跳过本条栈定制检查）"}

    try:
        data = json.loads(pkg.read_text(encoding="utf-8"))
    except Exception:
        data = {}

    deps = (data.get("dependencies") or {}) | (data.get("devDependencies") or {})
    if "next" not in deps:
        return {"status": "TODO", "score": 0.0, "rationale": "未检测到 Next.js 依赖", "fixspec": "该 repo 非 Next.js 项目（跳过本条栈定制检查）"}

    evidence.metrics["next_version"] = deps.get("next")

    return {
        "status": "WARN",
        "score": 0.7,
        "rationale": "已识别为 Next.js。GEO 常见失败来自 CSR-only 内容、或关键 meta/JSON-LD 没有在服务端渲染。",
        "fixspec": "请用 view-source/抓取 HTML 验证关键内容是否存在于服务端输出。营销页建议优先 SSG/SSR；同时确保 meta tags 与 JSON-LD 在服务端渲染。",
        "patch_plan": [{"type": "stack", "target": "nextjs", "action": "ensure_ssr_ssg_for_key_pages"}],
    }
