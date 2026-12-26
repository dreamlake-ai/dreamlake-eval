"""The public names of ``dreamlake_eval``, importable as ``dreamlake.evaluation``.

The code lives in ``dreamlake_eval``. This folder only points to it, so both
spellings give the same classes and functions. There must be no
``dreamlake/__init__.py`` here: that file belongs to the ``dreamlake`` package.
"""
from dreamlake_eval import *  # noqa: F401,F403
from dreamlake_eval import __all__, __version__, aggregate, model, workflow  # noqa: F401
