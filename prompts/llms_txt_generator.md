# llms_txt_generator prompt（生成 llms.txt）

你要为网站生成 /llms.txt（Markdown 格式）作为 LLM/RAG 的“知识快车道”。

要求：
- 按主题分组（产品/定价与费用/监管与合规/帮助中心/FAQ/安全与隐私/公司信息）
- 每组给出 3~8 个最重要链接（优先稳定、权威、可引用的页面）
- 对多语言/多地区站点：标注适用 locale（如 UK）
- 避免登录/后台链接
- 如果存在 handbook/docs/help center：优先选“概览/FAQ/术语/费用/时效/限制”页

输出：
- 完整 llms.txt 内容（Markdown）
