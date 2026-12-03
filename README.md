# SecurAppt CI/CD Pipeline Scanner

Runs SecurAppt's `cicd_pipeline_source_correlation_scanner` tool against
this repository on every push/PR, and fails the build if a finding at or
above a chosen severity shows up.

The tool itself lives in [SecurAppt](https://www.securappt.tech) (the
`blsproject` Django app) and analyzes GitHub Actions workflows together
with the repo's own source code, correlating a risky workflow
(unpinned action, `pull_request_target` checkout, script injection) with
a hardcoded secret in a script that workflow actually runs.

## Setup

1. Create a SecurAppt account and generate an API key from your
   account's **API Keys** page (`/auth/api-keys/` on the dashboard, or
   `POST /api/v1/auth/api-keys/`).
2. Add it as a GitHub repository secret, e.g. `SECURAPPT_API_KEY`.
3. Add a workflow step using this action:

```yaml
name: SecurAppt CI/CD Scan
on: [push, pull_request]
jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: JRMTechnologyServices/securappt-cicd-scanner@main
        with:
          api-key: ${{ secrets.SECURAPPT_API_KEY }}
          severity-threshold: high
```

The scan step exits non-zero (failing the job) when the scan's highest
severity is at or above `severity-threshold`.

## Running the CLI directly (without GitHub Actions)

```bash
export SECURAPPT_API_KEY=your-key-here
python3 -m securappt_cicd_scanner.cli --repo-path . --severity-threshold high
```

No dependencies beyond the Python 3 standard library.

## What gets scanned, and what doesn't

- Only `.github/workflows/*.yml` and other text files are read; binaries
  and common vendor/build directories (`.git`, `node_modules`, `vendor`,
  `dist`, `build`, `venv`, `.venv`, `__pycache__`, `.tox`) are skipped
  before packaging, client-side, mirroring the server's own excludes.
- Individual files over 200KB, and repos whose scannable contents
  exceed 100MB / 2000 files / the platform's 50MB upload limit, are
  rejected locally with a clear error instead of being uploaded.
- v1 scope is deliberately narrow: GitHub Actions workflows and one
  secret-pattern scanner only. Other CI providers and source scanners
  SecurAppt already covers individually are not yet correlated by this
  tool.

## Development

```bash
python3 -m unittest discover -s tests
```
