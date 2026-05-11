"""Pipeline validation and error attribution system.

Runs after pipeline completion to verify:
  1. All 9 stages produced output files
  2. Report is complete (no placeholder text, all sections present)
  3. Data quality meets thresholds
  4. Charts are generated

Failures are traced to root cause and stored in a unified attribution log.
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("ai_insight")

# ── Expected report sections (bilingual) ───────────────────────────
_REQUIRED_SECTIONS = [
    ("摘要 / Executive Summary", "executive_summary"),
    ("今日AI新闻 / Today's AI News", "article_list"),
    ("今日热点 / Today's Hotspots", "hotspots"),
    ("趋势判断 / Trend Dashboard", "trends"),
    ("风险与机会 / Risk & Opportunity", "alerts"),
    ("数据统计 / Data Summary", "data_summary"),
    ("可视化 / Visualizations", "charts"),
]

# Placeholder patterns that indicate incomplete content
_PLACEHOLDER_PATTERNS = [
    "待Claude生成",
    "待Claude分析",
    "待Claude深度分析",
    "pending Claude synthesis",
    "pending Claude review",
    "Detailed analysis pending",
    "Pattern match:",
]

# Critical fields that must not be null in extracted data
_CRITICAL_NON_NULL_FIELDS = ["title", "summary", "source_name", "language"]

_ATTRIBUTION_FILE = Path("data/pipeline_validation.json")


# ── Issue types for attribution ─────────────────────────────────────
class IssueType:
    MISSING_STAGE = "MISSING_STAGE_OUTPUT"
    PLACEHOLDER_TEXT = "PLACEHOLDER_TEXT"
    MISSING_SECTION = "MISSING_REPORT_SECTION"
    EMPTY_HOTSPOT = "EMPTY_HOTSPOT"
    DATA_QUALITY = "DATA_QUALITY"
    CHART_MISSING = "CHART_MISSING"
    DURATION_ZERO = "PIPELINE_DURATION_ZERO"
    ARTICLE_COUNT_MISMATCH = "ARTICLE_COUNT_MISMATCH"


# Stage → likely root cause for common failures
_STAGE_CAUSES = {
    "0-collect": {
        "root_cause": "RSS源不可用或网络问题导致采集失败",
        "fix": "检查 config.yaml 中的 RSS 源 URL 是否有效，网络是否可达。可设置 export AI_INSIGHT_MIN_ARTICLES_TOTAL=999 强制使用样本数据。",
    },
    "1-filter": {
        "root_cause": "规则关键词覆盖不足或原始数据为空",
        "fix": "检查 config.yaml 中 ai_keywords 列表，确认上游 Stage 0 输出了足够的文章。",
    },
    "2-extract": {
        "root_cause": "jieba 分词异常或启发式提取字段不足",
        "fix": "检查 jieba 是否正常安装，确认 extractor.py 中的关键词列表是否覆盖当前数据。",
    },
    "3-cluster": {
        "root_cause": "TF-IDF 向量化失败或 DBSCAN 参数不适用当前数据分布",
        "fix": "调整 config.yaml 中 min_hotspots/max_hotspots 或 clusterer.py 中的 eps 参数。",
    },
    "4-analyze": {
        "root_cause": "Stage 3 产出空集群或 _template_analysis 合成失败",
        "fix": "确认 clusters JSON 中 clusters 列表非空，检查 stage_4_analyze.py。",
    },
    "5-trend": {
        "root_cause": "趋势分析上下文数据不足",
        "fix": "确认 Stage 2/3/4 输出有效，检查 trend_analyzer.py。",
    },
    "6-risk": {
        "root_cause": "风险模式匹配过于严格或文章内容不包含风险信号",
        "fix": "检查 risk_assessor.py 中的 _RISK_PATTERNS，或降低 _MIN_UNIQUE_MATCHES。",
    },
    "7-report": {
        "root_cause": "Jinja2 模板渲染失败或上游数据缺失",
        "fix": "检查 templates/report_template.md 语法，确认所有上游 Stage 输出有效。",
    },
    "8-visualize": {
        "root_cause": "matplotlib 字体或数据格式问题",
        "fix": "检查中文字体配置，确认 Stage 2 输出的 categories/sentiment 非空。",
    },
}


def _load_json(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ── Stage output validation ──────────────────────────────────────────

def validate_stage_outputs(date_str: str) -> List[Dict[str, Any]]:
    """Check all 9 stages produced output files with valid content."""
    issues: List[Dict[str, Any]] = []

    stage_files = {
        "0-collect": Path(f"data/raw/raw_news_{date_str}.json"),
        "1-filter": Path(f"data/filtered/filtered_news_{date_str}.json"),
        "2-extract": Path(f"data/extracted/extracted_news_{date_str}.json"),
        "3-cluster": Path(f"data/clustered/clusters_{date_str}.json"),
        "4-analyze": Path(f"data/analyzed/analysis_{date_str}.json"),
        "5-trend": Path(f"data/trends/trends_{date_str}.json"),
        "6-risk": Path(f"data/risks/risks_{date_str}.json"),
        "7-report": Path(f"output/reports/daily_report_{date_str}.md"),
        "8-visualize": Path("output/charts/"),  # Directory check
    }

    for stage_name, path in stage_files.items():
        if stage_name == "8-visualize":
            chart_files = list(path.glob(f"*_{date_str}.png")) if path.exists() else []
            if len(chart_files) < 5:
                cause = _STAGE_CAUSES.get(stage_name, {})
                issues.append({
                    "stage": stage_name,
                    "type": IssueType.CHART_MISSING,
                    "detail": f"期望5张图表，实际{len(chart_files)}张",
                    "root_cause": cause.get("root_cause", ""),
                    "fix": cause.get("fix", ""),
                })
        elif not path.exists():
            cause = _STAGE_CAUSES.get(stage_name, {})
            issues.append({
                "stage": stage_name,
                "type": IssueType.MISSING_STAGE,
                "detail": f"缺失输出文件: {path}",
                "root_cause": cause.get("root_cause", ""),
                "fix": cause.get("fix", ""),
            })
        else:
            data = _load_json(path) if path.suffix == ".json" else None
            if data is not None:
                # Check content validity
                if stage_name == "0-collect" and data.get("total_count", 0) == 0:
                    issues.append({
                        "stage": stage_name, "type": IssueType.DATA_QUALITY,
                        "detail": "采集到0篇文章",
                        "root_cause": "所有RSS源不可用且未启用样本数据",
                        "fix": "检查网络连接，或在 config.yaml 中设置样本数据模式",
                    })
                if stage_name == "2-extract":
                    articles = data.get("articles", [])
                    null_sents = sum(1 for a in articles if a.get("sentiment") is None)
                    if null_sents > len(articles) * 0.5:
                        issues.append({
                            "stage": stage_name, "type": IssueType.DATA_QUALITY,
                            "detail": f"{null_sents}/{len(articles)} 文章 sentiment 为 null",
                            "root_cause": "Stage 2 启发式情感提取未执行",
                            "fix": "检查 extractor.py 中 guess_sentiment() 是否被正确调用",
                        })

    return issues


# ── Report completeness validation ───────────────────────────────────

def validate_report(date_str: str) -> List[Dict[str, Any]]:
    """Check the generated Markdown report for completeness."""
    issues: List[Dict[str, Any]] = []

    report_path = Path(f"output/reports/daily_report_{date_str}.md")
    if not report_path.exists():
        issues.append({
            "stage": "7-report", "type": IssueType.MISSING_STAGE,
            "detail": f"报告文件不存在: {report_path}",
            "root_cause": "Stage 7 报告编译失败",
            "fix": "运行 python scripts/run_daily.py --date {date_str} --stage 7",
        })
        return issues

    content = report_path.read_text(encoding="utf-8")

    # Check required sections
    for section_name, _ in _REQUIRED_SECTIONS:
        if section_name.split(" / ")[0] not in content and section_name.split(" / ")[1] not in content:
            issues.append({
                "stage": "7-report", "type": IssueType.MISSING_SECTION,
                "detail": f"缺失报告板块: {section_name}",
                "root_cause": "Jinja2 模板缺少对应板块或上游数据为空",
                "fix": f"检查 templates/report_template.md 是否包含 {section_name} 板块",
            })

    # Check for placeholder text
    for pattern in _PLACEHOLDER_PATTERNS:
        if pattern in content:
            # Find the line containing the pattern
            for line in content.split("\n"):
                if pattern in line:
                    issues.append({
                        "stage": "7-report", "type": IssueType.PLACEHOLDER_TEXT,
                        "detail": f"发现占位符文本: '{line.strip()[:80]}'",
                        "root_cause": "上游 Stage 未生成实际内容，模板回退到占位符",
                        "fix": "追溯相关 Stage 的输出，确认数据合成逻辑正确执行",
                    })
                    break

    # Check hotspots exist
    if "## 今日热点" not in content and "Today's Hotspots" not in content:
        issues.append({
            "stage": "3-cluster", "type": IssueType.MISSING_SECTION,
            "detail": "热点板块完全缺失",
            "root_cause": "Stage 3 聚类产出为0",
            "fix": "检查 clusterer.py 和 config.yaml 中的 min_hotspots 设置",
        })

    return issues


# ── Data quality validation ──────────────────────────────────────────

def validate_data_quality(date_str: str) -> List[Dict[str, Any]]:
    """Check extracted data quality thresholds."""
    issues: List[Dict[str, Any]] = []

    extracted_path = Path(f"data/extracted/extracted_news_{date_str}.json")
    if not extracted_path.exists():
        return issues

    data = _load_json(extracted_path)
    articles = data.get("articles", []) if data else []

    if not articles:
        issues.append({
            "stage": "2-extract", "type": IssueType.DATA_QUALITY,
            "detail": "提取到的文章数为0",
            "root_cause": "Stage 1 过滤后无AI相关文章",
            "fix": "检查 filter 阶段的关键词配置",
        })
        return issues

    # Check critical fields
    missing_fields: Dict[str, int] = {}
    for a in articles:
        for field in _CRITICAL_NON_NULL_FIELDS:
            if not a.get(field):
                missing_fields[field] = missing_fields.get(field, 0) + 1
    for field, count in missing_fields.items():
        if count > len(articles) * 0.3:
            issues.append({
                "stage": "2-extract", "type": IssueType.DATA_QUALITY,
                "detail": f"{count}/{len(articles)} 文章缺失 '{field}' 字段",
                "root_cause": "RSS解析不完整或样本数据缺字段",
                "fix": "检查 rss_fetcher.py 或 sample_data.py 中的字段填充逻辑",
            })

    # Check category/sentiment coverage
    null_sent = sum(1 for a in articles if a.get("sentiment") is None)
    empty_cats = sum(1 for a in articles if not a.get("categories"))
    if null_sent > len(articles) * 0.5:
        issues.append({
            "stage": "2-extract", "type": IssueType.DATA_QUALITY,
            "detail": f"{null_sent}/{len(articles)} 文章缺少情感标签",
            "root_cause": "guess_sentiment() 未生效或关键词覆盖不足",
            "fix": "检查 extractor.py 中的 _SENTIMENT_POSITIVE_ZH/_SENTIMENT_NEGATIVE_ZH",
        })
    if empty_cats > len(articles) * 0.5:
        issues.append({
            "stage": "2-extract", "type": IssueType.DATA_QUALITY,
            "detail": f"{empty_cats}/{len(articles)} 文章缺少类别标签",
            "root_cause": "guess_categories() 未生效",
            "fix": "检查 extractor.py 中的 _CATEGORY_KEYWORDS",
        })

    # Check consistent article counts across stages
    raw = _load_json(Path(f"data/raw/raw_news_{date_str}.json"))
    filtered = _load_json(Path(f"data/filtered/filtered_news_{date_str}.json"))
    if raw and filtered:
        raw_count = raw.get("total_count", 0)
        filtered_ai = sum(1 for a in filtered.get("articles", []) if a.get("is_ai_related"))
        if raw_count > 0 and filtered_ai == 0:
            issues.append({
                "stage": "1-filter", "type": IssueType.DATA_QUALITY,
                "detail": f"从{raw_count}篇文章中过滤出0篇AI相关",
                "root_cause": "AI关键词匹配规则过于严格",
                "fix": "检查 config.yaml 中 ai_keywords 列表",
            })

    return issues


# ── Pipeline stats validation ────────────────────────────────────────

def validate_pipeline_stats(stats: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Check pipeline execution statistics."""
    issues: List[Dict[str, Any]] = []

    if stats.get("total_duration", 0) == 0:
        issues.append({
            "stage": "orchestrator", "type": IssueType.DURATION_ZERO,
            "detail": "管线耗时为 0s，可能计时逻辑未正常执行",
            "root_cause": "run_daily.py 中 total_duration 计算时序问题",
            "fix": "检查 scripts/run_daily.py 中 total_duration 的赋值时机",
        })

    for stage_name, stage_info in stats.get("stages", {}).items():
        if stage_info.get("status") == "failed":
            cause = _STAGE_CAUSES.get(stage_name, {})
            issues.append({
                "stage": stage_name, "type": "STAGE_FAILED",
                "detail": str(stage_info.get("error", ""))[:200],
                "root_cause": cause.get("root_cause", f"Stage {stage_name} 执行异常"),
                "fix": cause.get("fix", f"检查对应 stage 代码和输入数据"),
            })

    return issues


# ── Root cause attribution engine ────────────────────────────────────

def attribute_root_cause(issues: List[Dict[str, Any]]) -> Dict[str, List[str]]:
    """Group issues by root cause for attribution analysis."""
    attribution: Dict[str, List[str]] = {}

    for issue in issues:
        cause = issue.get("root_cause", "Unknown")
        if cause not in attribution:
            attribution[cause] = []
        attribution[cause].append(issue["detail"])

    return attribution


def trace_failure_chain(issues: List[Dict[str, Any]]) -> List[str]:
    """Trace a failure chain from downstream symptom to upstream root.

    Returns an ordered list describing the causal chain.
    """
    chain: List[str] = []
    stages_order = [
        "0-collect", "1-filter", "2-extract", "3-cluster",
        "4-analyze", "5-trend", "6-risk", "7-report", "8-visualize",
    ]

    issue_stages = sorted(set(i["stage"] for i in issues),
                          key=lambda s: stages_order.index(s) if s in stages_order else 99)

    if not issue_stages:
        return chain

    earliest = issue_stages[0]
    earliest_issues = [i for i in issues if i["stage"] == earliest]

    chain.append(f"🔍 最早故障点: Stage {earliest}")
    for i in earliest_issues:
        chain.append(f"   ├─ {i['type']}: {i['detail']}")

    downstream = [s for s in issue_stages if stages_order.index(s) > stages_order.index(earliest)
                  if s in stages_order and earliest in stages_order]
    if downstream:
        chain.append(f"   └─ 下游影响: Stage {', '.join(downstream)} 也出现异常")

    return chain


# ── Unified attribution store ────────────────────────────────────────

def save_validation_result(
    date_str: str,
    all_issues: List[Dict[str, Any]],
    pipeline_stats: Dict[str, Any],
) -> Path:
    """Save validation results to unified attribution log.

    Appends to data/pipeline_validation.json for history tracking.
    """
    _ATTRIBUTION_FILE.parent.mkdir(parents=True, exist_ok=True)

    # Load existing history
    history: List[Dict[str, Any]] = []
    if _ATTRIBUTION_FILE.exists():
        with open(_ATTRIBUTION_FILE, "r", encoding="utf-8") as f:
            try:
                history = json.load(f)
            except json.JSONDecodeError:
                history = []

    # Build validation entry
    total_issues = len(all_issues)
    status = "PASS" if total_issues == 0 else "WARN" if total_issues <= 2 else "FAIL"
    attribution = attribute_root_cause(all_issues)
    chain = trace_failure_chain(all_issues) if all_issues else []

    entry = {
        "date": date_str,
        "validated_at": datetime.now(tz=timezone.utc).isoformat(),
        "status": status,
        "total_issues": total_issues,
        "pipeline_duration": pipeline_stats.get("total_duration", 0),
        "issues": all_issues,
        "attribution": attribution,
        "failure_chain": chain,
    }

    history.append(entry)

    # Keep last 30 days of history
    if len(history) > 30:
        history = history[-30:]

    with open(_ATTRIBUTION_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

    logger.info(f"Validation result ({status}): {total_issues} issues → {_ATTRIBUTION_FILE}")
    return _ATTRIBUTION_FILE


# ── Main validation entry point ──────────────────────────────────────

def run_validation(
    date_str: str,
    pipeline_stats: Dict[str, Any],
) -> Dict[str, Any]:
    """Run all validation checks and save attribution.

    Called by the orchestrator after pipeline completion.

    Returns:
        Dict with validation summary
    """
    logger.info(f"Running post-pipeline validation for {date_str}")

    all_issues: List[Dict[str, Any]] = []
    all_issues.extend(validate_stage_outputs(date_str))
    all_issues.extend(validate_report(date_str))
    all_issues.extend(validate_data_quality(date_str))
    all_issues.extend(validate_pipeline_stats(pipeline_stats))

    # Save to unified attribution store
    save_validation_result(date_str, all_issues, pipeline_stats)

    # Log summary
    if all_issues:
        logger.warning(f"Validation found {len(all_issues)} issue(s):")
        for issue in all_issues:
            logger.warning(f"  [{issue['stage']}] {issue['type']}: {issue['detail'][:100]}")
    else:
        logger.info("All validation checks passed — pipeline output is complete")

    return {
        "status": "PASS" if len(all_issues) == 0 else "WARN" if len(all_issues) <= 2 else "FAIL",
        "total_issues": len(all_issues),
        "issues": all_issues,
        "attribution_file": str(_ATTRIBUTION_FILE),
    }
