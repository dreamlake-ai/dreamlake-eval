"""``dreamlake.evaluation.cli`` is the module ``dreamlake_eval.cli``, not a copy."""
import sys

from dreamlake_eval import cli
from dreamlake_eval.cli import *  # noqa: F401,F403  (for editors and type checkers)

if __name__ == "__main__":
    raise SystemExit(cli.main())
sys.modules[__name__] = cli
