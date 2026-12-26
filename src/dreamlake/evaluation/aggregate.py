"""``dreamlake.evaluation.aggregate`` is the module ``dreamlake_eval.aggregate``, not a copy."""
import sys

from dreamlake_eval import aggregate
from dreamlake_eval.aggregate import *  # noqa: F401,F403  (for editors and type checkers)

sys.modules[__name__] = aggregate
