"""``dreamlake.evaluation.model`` is the module ``dreamlake_eval.model``, not a copy."""
import sys

from dreamlake_eval import model
from dreamlake_eval.model import *  # noqa: F401,F403  (for editors and type checkers)

sys.modules[__name__] = model
