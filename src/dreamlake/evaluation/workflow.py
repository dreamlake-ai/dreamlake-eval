"""``dreamlake.evaluation.workflow`` is the module ``dreamlake_eval.workflow``, not a copy."""
import sys

from dreamlake_eval import workflow
from dreamlake_eval.workflow import *  # noqa: F401,F403  (for editors and type checkers)

sys.modules[__name__] = workflow
