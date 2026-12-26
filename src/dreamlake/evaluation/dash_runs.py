"""``dreamlake.evaluation.dash_runs`` is the module ``dreamlake_eval.dash_runs``, not a copy."""
import sys

from dreamlake_eval import dash_runs
from dreamlake_eval.dash_runs import *  # noqa: F401,F403  (for editors and type checkers)

sys.modules[__name__] = dash_runs
