"""
Intentionally empty.

The real triage hook lives in the project-root conftest.py. This file used to
duplicate it (and crashed at import time by instantiating TriageAgent() before
pytest had decided whether to collect anything). You can delete this file
safely — pytest just needs the ai_triage/ directory to be importable, which
__init__.py already handles.
"""
