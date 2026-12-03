import unittest

from securappt_cicd_scanner.report import exit_code_for, format_summary


class FormatSummaryTestCase(unittest.TestCase):
    def test_includes_basic_counts(self):
        summary = format_summary({
            "files_scanned": 42, "workflow_files_found": [".github/workflows/ci.yml"],
            "finding_count": 3, "highest_severity": "medium",
        })
        self.assertIn("Files scanned: 42", summary)
        self.assertIn("Workflow files found: 1", summary)
        self.assertIn("Total findings: 3", summary)
        self.assertIn("Highest severity: medium", summary)

    def test_lists_correlated_finding_details(self):
        summary = format_summary({
            "correlated_findings": [{"detail": "workflow runs a script with a hardcoded secret"}],
        })
        self.assertIn("Correlated findings (1):", summary)
        self.assertIn("workflow runs a script with a hardcoded secret", summary)

    def test_handles_empty_output(self):
        summary = format_summary({})
        self.assertIn("Highest severity: none", summary)


class ExitCodeForTestCase(unittest.TestCase):
    def test_below_threshold_passes(self):
        self.assertEqual(exit_code_for("low", "high"), 0)
        self.assertEqual(exit_code_for("none", "low"), 0)

    def test_at_or_above_threshold_fails(self):
        self.assertEqual(exit_code_for("high", "high"), 1)
        self.assertEqual(exit_code_for("medium", "low"), 1)
        self.assertEqual(exit_code_for("high", "low"), 1)

    def test_unrecognized_severity_fails_closed(self):
        self.assertEqual(exit_code_for("supercritical", "high"), 1)


if __name__ == "__main__":
    unittest.main()
