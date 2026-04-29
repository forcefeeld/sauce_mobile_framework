# AI Failure Triage — pytest + Claude

Automatically analyzes test failures using Claude. No changes to your existing tests required.

## How it works

```
Test fails → conftest.py hook fires → TriageAgent sends context to Claude →
Claude returns structured JSON → summary printed inline + saved to triage_report.json
```

## Setup

```bash
pip install anthropic pytest pytest-bdd
export ANTHROPIC_API_KEY=sk-ant-...
```

Place `conftest.py` at the root of your test suite (or in any `tests/` directory).
The `ai_triage/` folder can live anywhere on your Python path.

## Run

```bash
pytest tests/ -v
```

## Output

**Inline (during run):**
```
============================================================
[AI Triage] ENVIRONMENT_ISSUE
Root Cause : Connection refused suggests the test database is not running
             or misconfigured in this environment.
Confidence : high
Action     : Verify postgres service is up and PGHOST/PGPORT env vars are set.
============================================================
```

**JSON report (`triage_report.json`):**
```json
[
  {
    "category": "environment_issue",
    "root_cause": "Connection refused to postgres://localhost:5432/testdb...",
    "confidence": "high",
    "recommended_action": "Verify the test database is running before the suite.",
    "fix_hint": null,
    "should_rerun": true,
    "test_name": "tests/test_login.py::test_database_connection",
    "test_file": "/path/to/tests/test_login.py",
    "scenario": null,
    "timestamp": "2025-04-27T12:00:00"
  }
]
```

## Category reference

| Category           | Meaning                                      |
|--------------------|----------------------------------------------|
| `real_bug`         | Application under test has a genuine defect  |
| `flaky_test`       | Timing, race condition, or random data issue |
| `environment_issue`| Infra, network, DB, or config problem        |
| `test_code_defect` | The test itself has a bug                    |
| `data_issue`       | Test data or fixture problem                 |
| `unknown`          | Insufficient context to classify             |

## CI/CD integration (GitHub Actions example)

```yaml
- name: Run tests with AI triage
  env:
    ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
  run: pytest tests/ -v

- name: Upload triage report
  uses: actions/upload-artifact@v3
  if: failure()
  with:
    name: ai-triage-report
    path: triage_report.json
```

## Extending the agent

- **Auto-rerun flaky tests**: check `should_rerun` in `pytest_runtest_makereport` and use `pytest-rerunfailures`
- **Open Jira tickets**: call the Jira API when `category == "real_bug"` and `confidence == "high"`
- **Slack alerts**: post triage summary to a channel on `real_bug` or `environment_issue`
- **HTML report**: use `pytest-html` and attach `report.ai_triage` to the report via a plugin hook

## Project structure

```
your-project/
├── conftest.py              ← drop this at your test root
├── ai_triage/
│   ├── triage_agent.py      ← Claude API integration
│   └── features/            ← your Behave feature files
└── tests/
    └── test_login.py        ← your existing tests, unchanged
```
