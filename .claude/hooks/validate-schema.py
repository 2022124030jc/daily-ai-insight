#!/usr/bin/env python
"""PostToolUse hook: validate JSON files against Pydantic schemas.

Triggered after any Write tool call. Checks if the written file
is a JSON file in data/ or output/ and validates its structure.

Exit codes:
  0: Validation passed or not applicable
  2: Schema violation (blocks the operation)
"""

import json
import sys
from pathlib import Path

# Map of directory patterns to expected schema requirements
# (simplified: checks for key fields rather than full Pydantic validation)
SCHEMA_REQUIREMENTS = {
    "data/raw": {"required": ["date", "articles"], "article_fields": ["id", "title", "source_name", "language"]},
    "data/filtered": {"required": ["date", "articles"], "article_fields": ["is_ai_related", "ai_relevance_score"]},
    "data/extracted": {"required": ["date", "articles"], "article_fields": ["entities", "keywords", "sentiment"]},
    "data/clustered": {"required": ["date", "clusters"], "cluster_fields": ["id", "title", "article_count"]},
    "data/analyzed": {"required": ["date", "analyses"], "analysis_fields": ["hotspot_id", "background", "impact_analysis"]},
    "data/trends": {"required": ["date", "trends"], "trend_fields": ["dimension", "direction", "confidence"]},
    "data/risks": {"required": ["date", "assessments"], "assessment_fields": ["article_id"]},
    "output/reports": None,  # Markdown files, skip validation
    "output/charts": None,   # Image files, skip validation
}


def validate_file(filepath: str) -> tuple[bool, str]:
    """Validate a JSON file against its expected schema.

    Returns:
        (is_valid, message)
    """
    path = Path(filepath)

    # Only validate JSON files
    if path.suffix != ".json":
        return True, f"Skipping non-JSON file: {path.name}"

    # Determine which schema to apply
    path_str = str(path).replace("\\", "/")
    matched_schema = None
    for pattern, schema in SCHEMA_REQUIREMENTS.items():
        if pattern in path_str:
            matched_schema = schema
            break

    if matched_schema is None:
        return True, f"No schema for: {path.name}"

    if matched_schema is None:  # Explicit skip (None schema)
        return True, f"Skipping: {path.name}"

    # Read and parse JSON
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        return False, f"Invalid JSON: {e}"
    except Exception as e:
        return False, f"Read error: {e}"

    # Check required top-level fields
    for field in matched_schema.get("required", []):
        if field not in data:
            return False, f"Missing required field: '{field}'"

    # If articles list, check first article for required fields
    if "article_fields" in matched_schema and "articles" in data:
        articles = data["articles"]
        if not articles:
            return True, "Empty articles list (OK)"
        first = articles[0]
        for field in matched_schema["article_fields"]:
            if field not in first:
                return False, f"Article missing field: '{field}'"

    # If clusters list, check first cluster
    if "cluster_fields" in matched_schema and "clusters" in data:
        clusters = data["clusters"]
        if clusters:
            first = clusters[0]
            for field in matched_schema["cluster_fields"]:
                if field not in first:
                    return False, f"Cluster missing field: '{field}'"

    # If analyses list
    if "analysis_fields" in matched_schema and "analyses" in data:
        analyses = data["analyses"]
        if analyses:
            first = analyses[0]
            for field in matched_schema["analysis_fields"]:
                if field not in first:
                    return False, f"Analysis missing field: '{field}'"

    # If trends list
    if "trend_fields" in matched_schema and "trends" in data:
        trends = data["trends"]
        if trends:
            first = trends[0]
            for field in matched_schema["trend_fields"]:
                if field not in first:
                    return False, f"Trend missing field: '{field}'"

    # If assessments list
    if "assessment_fields" in matched_schema and "assessments" in data:
        assessments = data["assessments"]
        if assessments:
            first = assessments[0]
            for field in matched_schema["assessment_fields"]:
                if field not in first:
                    return False, f"Assessment missing field: '{field}'"

    return True, f"Schema valid: {path.name}"


def main():
    if len(sys.argv) < 2:
        # No file path provided, skip
        sys.exit(0)

    filepath = sys.argv[1]

    # Skip if file doesn't exist (might be deleted or moved)
    if not Path(filepath).exists():
        sys.exit(0)

    is_valid, message = validate_file(filepath)

    if is_valid:
        print(f"[validate-schema] OK: {message}")
        sys.exit(0)
    else:
        print(f"[validate-schema] FAIL: {message}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
