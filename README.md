# Daily AI Insight Engine

每日 AI 舆情分析日报系统 — 从中文/英文 RSS 新闻源自动采集、过滤、提取、聚类、分析，生成结构化的 AI 行业日报。

> **设计理念**：Multi-stage pipeline + Harness Engineering。绝不允许将原始数据一次性丢给 AI（Anti-One-Shot-Dump）。

## 报告展示 / Demo Report

**[📋 查看示例日报 (2026-05-11)](demo/daily_report_2026-05-11.md)**

![Category Distribution](demo/category_dist_2026-05-11.png)
![Sentiment Analysis](demo/sentiment_2026-05-11.png)
![Source Coverage](demo/source_coverage_2026-05-11.png)
![Word Cloud](demo/wordcloud_2026-05-11.png)
![Trend Radar](demo/trend_radar_2026-05-11.png)

## 项目结构 / Project Structure

```
daily_AI_insight/
│
├── CLAUDE.md                    # 项目宪法 — 防一锅端规则、技术栈、Skill 调用说明
├── config.yaml                  # 全局配置（12 RSS源、36+关键词、管线参数）
├── requirements.txt
│
├── prompts/                     # 7 个独立 Prompt 文件（版本控制，不与代码耦合）
│   ├── filter.txt               #   Stage 1: AI 相关性过滤
│   ├── extract.txt              #   Stage 2: 结构化提取
│   ├── cluster.txt              #   Stage 3: 聚类验证
│   ├── deep_analysis.txt        #   Stage 4: 深度分析（每热点一次）
│   ├── trend_judgment.txt       #   Stage 5: 四维度趋势判断
│   ├── risk_assessment.txt      #   Stage 6: 风险/机会识别
│   └── report_synthesis.txt     #   Stage 7: 执行摘要 + 叙事润色
│
├── src/
│   ├── models/                  # Pydantic v2 数据模型
│   │   ├── news_item.py         #   NewsItem — 核心新闻模型（4层字段）
│   │   ├── hotspot.py           #   HotspotCluster — 热点聚类
│   │   ├── trend.py             #   TrendJudgment — 趋势判断
│   │   └── report.py            #   DailyReport — 日报顶层容器
│   │
│   ├── collector/               # Stage 0: 新闻采集
│   │   ├── rss_fetcher.py       #   RSS 抓取 + 去重（feedparser）
│   │   ├── sources.py           #   12 个 RSS 源配置加载
│   │   └── sample_data.py       #   20 条手选样本数据（离线兜底）
│   │
│   ├── analysis/                # 分析引擎
│   │   ├── classifier.py        #   规则 + AI 相关性分类器
│   │   ├── extractor.py         #   正则 + 关键词预提取 + 启发式情感/类别
│   │   ├── clusterer.py         #   TF-IDF + DBSCAN + 强制拆分策略
│   │   ├── trend_analyzer.py    #   趋势上下文聚合
│   │   ├── risk_assessor.py     #   模式预检 + 质量过滤
│   │   └── nlp_utils.py         #   jieba 中文分词封装
│   │
│   ├── pipeline/                # 管线编排（9 个 Stage 独立脚本）
│   │   ├── stage_0_collect.py   #   采集：RSS → 去重 → 样本数据兜底
│   │   ├── stage_1_filter.py    #   过滤：规则预筛 → Claude 边界分类
│   │   ├── stage_2_extract.py   #   提取：正则预提取 → Claude 结构化
│   │   ├── stage_3_cluster.py   #   聚类：TF-IDF + DBSCAN → 热点分组
│   │   ├── stage_4_analyze.py   #   深度分析：每热点独立分析（1 热点/次）
│   │   ├── stage_5_trend.py     #   趋势：四维度判断（技术/应用/政策/投资）
│   │   ├── stage_6_risk.py      #   风险：模式预检 → 信号识别
│   │   ├── stage_7_report.py    #   报告：Jinja2 模板 + 数据驱动合成
│   │   ├── stage_8_visualize.py #   可视化：5 张 matplotlib 图表
│   │   └── validate_pipeline.py #   流水线验证 + 错误归因系统
│   │
│   ├── report/                  # 报告引擎
│   │   ├── template.py          #   Jinja2 模板引擎 + 摘要合成
│   │   └── markdown_writer.py   #   Markdown 文件写入
│   │
│   ├── visualize/               # 可视化引擎
│   │   ├── charts.py            #   柱状图/饼图/雷达图（matplotlib）
│   │   ├── wordcloud_gen.py     #   中英文词云（wordcloud）
│   │   └── dashboard.py         #   多图表一键生成
│   │
│   └── utils/                   # 工具层
│       ├── config.py            #   YAML 配置 + 环境变量覆盖
│       └── logging_config.py    #   结构化日志 + 阶段计时器
│
├── .claude/                     # Harness Engineering 层
│   ├── settings.json            #   Hooks 配置（Write 后校验 + Prompt 前检查）
│   ├── hooks/
│   │   ├── validate-schema.py   #   JSON 输出 Schema 校验
│   │   └── check-stage-output.py#   阶段输出完整性 + 报告质量检查
│   └── skills/                  #   9 个封装 Skill（每阶段一个）
│       ├── collect-news/        #   /collect-news → 抓取新闻
│       ├── filter-ai/           #   /filter-ai → AI 相关性过滤
│       ├── extract-insights/    #   /extract-insights → 结构化提取
│       ├── cluster-hotspots/    #   /cluster-hotspots → 热点聚类
│       ├── deep-analyze/        #   /deep-analyze → 深度分析
│       ├── judge-trends/        #   /judge-trends → 趋势判断
│       ├── assess-risks/        #   /assess-risks → 风险/机会评估
│       ├── generate-report/     #   /generate-report → 报告编译
│       └── visualize/           #   /visualize → 图表生成
│
├── data/                        # 中间数据（每阶段独立目录）
│   ├── raw/                     #   Stage 0 输出
│   ├── filtered/                #   Stage 1 输出
│   ├── extracted/               #   Stage 2 输出
│   ├── clustered/               #   Stage 3 输出
│   ├── analyzed/                #   Stage 4 输出
│   ├── trends/                  #   Stage 5 输出
│   ├── risks/                   #   Stage 6 输出
│   └── pipeline_validation.json #   流水线验证历史 + 错误归因
│
├── output/
│   ├── reports/                 #   最终 Markdown 日报
│   └── charts/                  #   可视化 PNG 图表
│
├── demo/                        #   示例报告（版本控制）
├── templates/
│   └── report_template.md       #   Jinja2 报告模板
├── scripts/
│   └── run_daily.py             #   一键运行入口 + 验证系统
├── docs/                        #   说明文档
│   ├── ARCHITECTURE.md
│   ├── PIPELINE.md
│   ├── SCHEMA.md
│   └── USAGE.md
└── tests/                       #   41 个测试用例
    ├── test_collector.py
    ├── test_pipeline.py
    ├── test_extractor.py
    ├── test_clusterer.py
    └── test_report.py
```

## Harness Engineering 设计

系统采用 **三层 Harness Engineering 架构**，确保 Claude 的能力被精准、安全地编排：

```
┌─────────────────────────────────────────────┐
│              CLAUDE.md (项目宪法)              │
│   · 管线多阶段约束 / 禁止一锅端规则              │
│   · 批量上限: Filter≤5条, Extract≤3条,        │
│     Deep Analyze≤1热点                        │
│   · 文件命名规范 / 技术栈约定                   │
└─────────────────────────────────────────────┘
                      │
        ┌─────────────┼─────────────┐
        ▼              ▼              ▼
┌───────────┐  ┌───────────┐  ┌───────────┐
│  9 Skills  │  │  2 Hooks   │  │ Prompts/  │
│  能力封装   │  │  自动校验   │  │  独立管理   │
├───────────┤  ├───────────┤  ├───────────┤
│ · 每阶段    │  │ · PostWrite│  │ · 7个文件   │
│   一个Skill │  │   验证JSON │  │ · 版本控制   │
│ · 输入/输出 │  │ · PrePrompt│  │ · 独立调优   │
│   显式定义  │  │   检查输出 │  │ · 与代码解耦 │
│ · 批量限制  │  │ · 永不阻断 │  │             │
│   强制执行  │  │   仅告警   │  │             │
└───────────┘  └───────────┘  └───────────┘
```

### 防"一锅端"策略

| 阶段 | 纯代码处理 | Claude 调用 | 批量限制 |
|------|-----------|------------|---------|
| 0. 采集 | RSS 抓取、去重 | 无 | — |
| 1. 过滤 | 关键词匹配 (36中+29英) | 边界文章分类 | 5条/次 |
| 2. 提取 | 正则+分词预提取 | 结构化字段抽取 | 3条/次 |
| 3. 聚类 | TF-IDF + DBSCAN | 聚类验证/合并 | 1次(摘要) |
| 4. 深度分析 | 无 | 逐热点分析 | 1热点/次 |
| 5. 趋势 | 统计聚合 | 四维度判断 | 1次(聚合) |
| 6. 风险 | 模式预筛+去重 | 信号验证 | 3条/次 |
| 7. 报告 | Jinja2 渲染 | 摘要+叙事 | 1次(聚合) |
| 8. 可视化 | matplotlib 绘制 | 无 | — |

## 快速开始 / Quick Start

```bash
# 安装依赖
pip install -r requirements.txt

# 一键生成日报
python scripts/run_daily.py --date 2026-05-12

# 从失败阶段恢复
python scripts/run_daily.py --date 2026-05-12 --stage 3

# 使用 Skills (Harness 模式)
/collect-news 2026-05-12      # 采集新闻
/filter-ai 2026-05-12         # AI 相关性过滤
/extract-insights 2026-05-12  # 结构化提取
/cluster-hotspots 2026-05-12  # 热点聚类
/deep-analyze 2026-05-12      # 深度分析
/judge-trends 2026-05-12      # 趋势判断
/assess-risks 2026-05-12      # 风险/机会评估
/generate-report 2026-05-12   # 报告编译
/visualize 2026-05-12         # 图表生成
```

## 数据源 / Data Sources

### RSS 源（12个，6中 + 6英）

| 中文源 | 英文源 |
|--------|--------|
| 机器之心 (jiqizhixin.com) | TechCrunch AI |
| 36氪 (36kr.com) | The Verge AI |
| 虎嗅 (huxiu.com) | VentureBeat AI |
| 量子位 (qbitai.com) | MIT Technology Review AI |
| 雷锋网 (leiphone.com) | Ars Technica AI |
| 极客公园 (geekpark.net) | ZDNet AI |

### 数据选择理由

1. **中英文混合覆盖**：中文源覆盖国内 AI 创投/政策/产业动态，英文源覆盖全球技术前沿
2. **多样性保障**：涵盖科技媒体（TechCrunch、36氪）+ 学术机构（MIT TR）+ 行业垂直（雷锋网）
3. **RSS 标准化**：所有源提供标准 RSS/Atom feed，`feedparser` 统一解析，30s 超时容错
4. **离线兜底**：`sample_data.py` 提供 20 条手选样本（10中+10英），确保系统在任何情况下可运行
5. **自动去重**：基于 `difflib.SequenceMatcher`（85% 相似度阈值）去重

## 结构化数据模型 / Schema

系统设计了一个 **4 层字段体系**（详见 `docs/SCHEMA.md`）：

```
NewsItem
├── 身份层     → id, source_url, source_name, language, publish_time
├── 内容层     → title, summary
├── AI相关性   → is_ai_related, relevance_score, relevance_reason
├── 结构化提取  → entities[], technologies[], domains[], keywords[]
│               sentiment (4值枚举), impact_level (3值), categories (6类)
│               novelty_score, controversy_score, actionability_score
└── 风险机会   → risk_signals[], opportunity_signals[]
```

**设计原则**：每个字段有明确的枚举/类型，支持跨天查询、趋势追踪和知识图谱构建。

## Prompts

所有 7 个 Claude 调用的 Prompt 独立存放在 `prompts/` 目录，与代码解耦：

| Prompt 文件 | 用途 | 批量限制 |
|------------|------|---------|
| [`filter.txt`](prompts/filter.txt) | AI 相关性分类 | 5条/次 |
| [`extract.txt`](prompts/extract.txt) | 结构化字段提取 | 3条/次 |
| [`cluster.txt`](prompts/cluster.txt) | 聚类验证/合并 | 1次 |
| [`deep_analysis.txt`](prompts/deep_analysis.txt) | 热点深度分析 | 1热点/次 |
| [`trend_judgment.txt`](prompts/trend_judgment.txt) | 四维度趋势判断 | 1次 |
| [`risk_assessment.txt`](prompts/risk_assessment.txt) | 风险/机会识别 | 3条/次 |
| [`report_synthesis.txt`](prompts/report_synthesis.txt) | 执行摘要+叙事 | 1次 |

## 流水线验证 / Pipeline Validation

每次流水线运行后自动触发验证（`src/pipeline/validate_pipeline.py`），检测 7 种问题类型：

- `MISSING_STAGE_OUTPUT` — Stage 输出文件缺失
- `PLACEHOLDER_TEXT` — 报告含占位符（"待Claude生成"）
- `MISSING_REPORT_SECTION` — 报告板块缺失
- `DATA_QUALITY` — 数据质量不达标（sentiment 空值率 > 50%）
- `CHART_MISSING` — 图表数量不足
- `STAGE_FAILED` — Stage 执行异常
- `PIPELINE_DURATION_ZERO` — 计时异常

所有验证结果（含根因分析和修复建议）统一存储在 `data/pipeline_validation.json`。

## 测试 / Tests

```bash
python -m pytest tests/ -v          # 41 个测试
python -m pytest tests/ --cov=src   # 含覆盖率
```

## 技术栈 / Tech Stack

| 层级 | 技术 |
|------|------|
| 语言 | Python 3.10+ |
| 数据模型 | Pydantic v2 |
| RSS 解析 | feedparser |
| 中文 NLP | jieba |
| 向量化/聚类 | scikit-learn (TF-IDF + DBSCAN) |
| 可视化 | matplotlib + wordcloud |
| 报告模板 | Jinja2 |
| 配置 | YAML + 环境变量覆盖 |
| AI 引擎 | Claude Code (Skills/Hooks) |
