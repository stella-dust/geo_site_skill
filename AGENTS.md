# 给代码代理（Claude Code / Codex）的操作指引

你正在一个 GEO（Generative Engine Optimization）审计与修复任务中工作。

目标：
1) 运行审计：生成 `output/geo_report_YYYYMMDD_HHMMSS.md`
2) 按优先级（P0→P2）逐条修复
3) 能自动改的就直接改；需要人工确认的输出为 TODO/Backlog

## 建议执行顺序

1. 运行审计（只读）
- 优先启用 snapshot + repo 两条通道
- 如果环境支持 Playwright/MCP，启用渲染快照以识别动态占位

2. 读取最新的 `output/geo_report_YYYYMMDD_HHMMSS.md`
- 遍历 rules，按 severity 排序
- 对每条 rule：
  - 查看 evidence（定位到 URL/DOM path/文件）
  - 执行 fixspec
  - 若存在 patch 草案（手工生成），优先复用

3. 生成 PR
- 将改动限制在“最小可行修复”
- 对风险项（合规/法律实体/收费）仅输出建议，不擅自改动文案

## 重要约束
- 不要一次把整站所有页面都塞进上下文；每次只处理一条 rule 的 evidence pack。
- 默认不要改动任何登录/后台路径策略（除非明确要求）。
