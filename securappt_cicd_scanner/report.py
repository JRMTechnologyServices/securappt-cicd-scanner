SEVERITY_ORDER = {"none": 0, "low": 1, "medium": 2, "high": 3}


def format_summary(output_data: dict) -> str:
    lines = [
        f"Files scanned: {output_data.get('files_scanned', 0)}",
        f"Workflow files found: {len(output_data.get('workflow_files_found') or [])}",
        f"Total findings: {output_data.get('finding_count', 0)}",
        f"Highest severity: {output_data.get('highest_severity', 'none')}",
    ]
    correlated = output_data.get("correlated_findings") or []
    if correlated:
        lines.append("")
        lines.append(f"Correlated findings ({len(correlated)}):")
        for finding in correlated:
            lines.append(f"  - {finding.get('detail', '')}")
    return "\n".join(lines)


def exit_code_for(highest_severity: str, threshold: str) -> int:
    """0 if highest_severity is below threshold, 1 if at or above it.
    An unrecognized severity string is treated as the most severe
    (fail closed) rather than silently passing the build."""
    severity_value = SEVERITY_ORDER.get(highest_severity, SEVERITY_ORDER["high"])
    threshold_value = SEVERITY_ORDER.get(threshold, SEVERITY_ORDER["high"])
    return 1 if severity_value >= threshold_value else 0
