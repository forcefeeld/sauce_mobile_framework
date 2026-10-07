"""
Binds features/login.feature to pytest-bdd.

`scenarios(...)` generates one pytest test per Scenario in the feature file,
reusing the step definitions registered in steps/login_steps.py (pytest-bdd
discovers them automatically from any imported module — the import below is
what makes them visible).
"""

from pytest_bdd import scenarios

# pytest-bdd 7.x only discovers step defs that are importable into the test
# module's namespace (or defined in a conftest.py in scope). A bare `import`
# of the module is not enough — the names have to land here.
from steps.login_steps import *  # noqa: F401,F403

# Path is resolved relative to this test file.
scenarios("../features/login.feature")
