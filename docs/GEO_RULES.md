# GEO 规则说明（GEO-10 + GEO-Plus）

本文件是对规则包的设计说明，便于扩展与维护。

## GEO-10（核心）

1. c01_fraggle：倒金字塔内容模型（答案优先）
- 原理：LLM/RAG 抽取通常偏好页面顶部短摘要；把“定义型摘要”放在 H1/H2 后的前 10% 可提高被直接引用/零位置片段的概率。

2. c02_fact_density：事实密度
- 原理：事实密集、可验证的内容更容易被模型信任并带来源引用；同时要避免“动态占位/抽取为 0”的风险。

3. c03_semantic_footprint：语义足迹/Topic Cluster
- 原理：查询扇出（fan-out）会拆分子问题，FAQ/相邻主题覆盖能提高召回面。

4. c04_machine_readability：机器可读性（JS 动态）
- 原理：增强检索阶段常用的抓取器可能不执行 JS；关键内容只在渲染后出现会被丢失。

5. c05_schema_jsonld：JSON-LD Schema
- 原理：把非结构化文本转为机器可读数据，减少歧义，强化实体关联与富结果。

6. c06_semantic_html：语义 HTML
- 原理：正确的标题/列表/表格语义可提升抽取准确性，适配 AI 概览片段化需求。

7. c07_entity_authority：实体权威与关联（站内可验证）
- 原理：sameAs、监管/安全等权威入口增强实体置信度；站外 PR/co-citation 输出待办。

8. c08_entity_consistency：实体一致性（NAP）
- 原理：一致性是知识图谱条目建立与置信度提升的基础；差异会导致实体割裂。

9. c09_robots_policy：robots 与 bots 矩阵
- 原理：被检索前提是可抓取；同时要避免后台/敏感路径污染语料与风险暴露。

10. c10_llms_txt：llms.txt
- 原理：为 Agent/抓取器提供低成本入口，提升核心知识被索引与被引用概率；需要质量分级。

## GEO-Plus（扩展）

p01_i18n_canonical_hreflang：
- 多地区站点的重复/消歧核心手段，直接影响 SEO 与 GEO 的稳定召回。

p02_sitemap_health：
- sitemap 是发现性基础设施；不可抓取/错误会直接影响索引覆盖与新内容发现。

p03_attribution_readiness：
- 专门评估“可引用声明”的就绪度：定义句、数据句、时间信号、锚点可定位性等。
