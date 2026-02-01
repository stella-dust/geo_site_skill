---
name: geo_site
version: 0.1.0
description: >
  面向目标网站代码库的 GEO（Generative Engine Optimization）综合体检与修复建议 Skill。
  同时支持“前端可见内容快照体检（Browser Snapshot）+ 代码库/构建产物体检（Repo Audit）+ 站外权威/实体验证（Offsite）”三条通道，
  输出可执行的改动建议。
author: GEO Project
license: MIT
tags:
  - GEO
  - SEO
  - LLM
  - RAG
  - web-audit
entrypoints:
  - bin/geo_site
  - bin/geo_site.cmd
  - bin/geosite
  - bin/geosite.cmd
  - bin/geo_audit
  - src/cli.py
inputs:
  required:
    - base_url
  optional:
    - repo_path
outputs:
  - output/geo_report_YYYYMMDD_HHMMSS.md
capabilities:
  - Crawl and snapshot visible content (optional JS render)
  - Audit repo/build outputs for semantic HTML and JSON-LD schema
  - Check robots/sitemap/llms.txt and crawlability
  - Generate fix specs (non-destructive)
  - Token-budgeted modular tasks (GEO-10 + GEO-Plus)
---
# geo_site_skill

这是一个“可编排、可扩展、可控上下文预算”的 GEO 体检 Skill：把 GEO 检测拆成独立任务（Todo/Checks），每个任务只消耗自己需要的证据包（Evidence Pack），最后汇总成报告与可选补丁。

> 推荐用法：把 `geo_site_skill/` 复制到 `C:\Users\<you>\.codex\skills\geo_site\`，然后在 Codex 里用 **/geo_site** 直接运行。

## /geosite 运行方式（推荐）

在 Claude Code 中（或能调用 skills 的环境中）：

- 线上站点 + 本地源码（以 repo 为主，线上为辅）：
  - `--base-url` 指向线上站点（用于抓取可见内容 / robots / sitemap / llms.txt）
  - `--repo-path` 指向本地源码（用于定位文件与给出可执行修复建议）

示例（Windows）：
- `/geo_site --base-url https://builderstream.info/ --repo-path D:\Project_GEO\00_geo_site_skill\target_sites\bs-landingpage2`

输出：
- 仅输出 1 份报告（LLM 友好，可直接作为 Codex 修复 prompt）：
  - `D:\Project_GEO\00_geo_site_skill\output\geo_report_YYYYMMDD_HHMMSS.md`

快速开始请看根目录 README.md。
