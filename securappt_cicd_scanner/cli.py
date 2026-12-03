import argparse
import os
import sys

from .archive import ArchiveTooLargeError, build_repo_archive
from .client import ApiError, execute_tool
from .report import exit_code_for, format_summary

DEFAULT_API_BASE = "https://www.securappt.tech/api/v1"
TOOL_KEY = "cicd_pipeline_source_correlation_scanner"


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Run SecurAppt's CI/CD pipeline + source correlation scanner against this repository."
    )
    parser.add_argument("--repo-path", default=".", help="Path to the repository to scan (default: current directory).")
    parser.add_argument(
        "--api-key", default=None,
        help="SecurAppt API key. Falls back to the SECURAPPT_API_KEY environment variable.",
    )
    parser.add_argument("--api-base", default=DEFAULT_API_BASE, help=f"SecurAppt API base URL (default: {DEFAULT_API_BASE}).")
    parser.add_argument(
        "--severity-threshold", default="high", choices=["low", "medium", "high"],
        help="Fail the build at or above this severity (default: high).",
    )
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    api_key = args.api_key or os.environ.get("SECURAPPT_API_KEY")
    if not api_key:
        print("No API key provided. Pass --api-key or set SECURAPPT_API_KEY.", file=sys.stderr)
        return 2

    try:
        archive_bytes = build_repo_archive(args.repo_path)
    except ArchiveTooLargeError as e:
        print(f"Could not package repository: {e}", file=sys.stderr)
        return 2

    try:
        result = execute_tool(args.api_base, api_key, TOOL_KEY, archive_bytes)
    except ApiError as e:
        print(f"SecurAppt API error ({e.status_code}): {e.message}", file=sys.stderr)
        return 2

    if result.get("status") != "success":
        print(f"Scan failed: {result.get('error_message', 'unknown error')}", file=sys.stderr)
        return 2

    output_data = result.get("output_data") or {}
    print(format_summary(output_data))
    return exit_code_for(output_data.get("highest_severity", "none"), args.severity_threshold)


if __name__ == "__main__":
    sys.exit(main())
