"""
TriageAgent — Sends test failure context to Claude and parses structured triage output.
"""

import os
import json
import anthropic
from datetime import datetime, timezone


TRIAGE_SYSTEM_PROMPT = """You are an expert QA engineer specializing in test failure analysis.
You will receive context about a failed automated test (pytest + Behave/BDD).

Analyze the failure and respond ONLY with a valid JSON object — no markdown, no preamble.

The JSON must have exactly these fields:
{
  "category": one of ["real_bug", "flaky_test", "environment_issue", "test_code_defect", "data_issue", "unknown"],
  "root_cause": "1-2 sentence explanation of the most likely root cause",
  "confidence": one of ["high", "medium", "low"],
  "recommended_action": "specific action for the QA engineer to take",
  "fix_hint": "optional code-level hint or suggested change (null if not applicable)",
  "should_rerun": true or false
}

Category definitions:
- real_bug: The application under test has a genuine defect
- flaky_test: Test is likely non-deterministic (timing, race condition, random data)
- environment_issue: Infra, network, DB, or config problem unrelated to the app
- test_code_defect: The test itself has a bug or is poorly written
- data_issue: Test data, fixtures, or seed data problem
- unknown: Insufficient information to classify
"""


class TriageAgent:
    def __init__(self):
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "ANTHROPIC_API_KEY environment variable is not set."
            )
        self.client = anthropic.Anthropic(api_key=api_key)
        # Haiku is ~60x cheaper than Opus and more than capable of classifying
        # a traceback into one of six categories. Override via env var if you
        # want to A/B against Sonnet or Opus on hard failures.
        self.model = os.environ.get("TRIAGE_MODEL", "claude-haiku-4-5")

    def analyze(self, failure_context: dict) -> dict:
        """
        Send failure context to Claude and return structured triage result.

        Args:
            failure_context: dict with test metadata and failure details

        Returns:
            dict with triage fields + original context + timestamp
        """
        user_message = self._build_prompt(failure_context)

        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=512,
                system=TRIAGE_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_message}],
            )

            raw_response = message.content[0].text.strip()
            triage = json.loads(raw_response)

        except json.JSONDecodeError as e:
            triage = {
                "category": "unknown",
                "root_cause": f"AI triage response could not be parsed: {e}",
                "confidence": "low",
                "recommended_action": "Review failure manually",
                "fix_hint": None,
                "should_rerun": False,
            }
        except anthropic.APIError as e:
            triage = {
                "category": "unknown",
                "root_cause": f"Anthropic API error: {e}",
                "confidence": "low",
                "recommended_action": "Check API key and connectivity",
                "fix_hint": None,
                "should_rerun": False,
            }

        # Merge triage result with original context and timestamp
        return {
            **triage,
            "test_name": failure_context.get("test_name"),
            "test_file": failure_context.get("test_file"),
            "scenario": failure_context.get("scenario"),
            "platform": failure_context.get("platform"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def _build_prompt(self, ctx: dict) -> str:
        parts = [
            f"Test ID      : {ctx.get('test_name', 'unknown')}",
            f"Test file    : {ctx.get('test_file', 'unknown')}",
            f"Function     : {ctx.get('test_function', 'unknown')}",
        ]

        if ctx.get("feature_file"):
            parts.append(f"Feature file : {ctx['feature_file']}")
        if ctx.get("scenario"):
            parts.append(f"Scenario     : {ctx['scenario']}")
        if ctx.get("markers"):
            parts.append(f"Markers      : {', '.join(ctx['markers'])}")

        parts.append("\n--- Failure traceback ---")
        parts.append(ctx.get("longrepr", "No traceback available"))

        return "\n".join(parts)
