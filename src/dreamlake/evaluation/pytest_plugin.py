"""``dreamlake.evaluation.pytest_plugin`` is the module ``dreamlake_eval.pytest_plugin``, not a copy."""
import sys

from dreamlake_eval import pytest_plugin
from dreamlake_eval.pytest_plugin import *  # noqa: F401,F403  (for editors and type checkers)

sys.modules[__name__] = pytest_plugin
