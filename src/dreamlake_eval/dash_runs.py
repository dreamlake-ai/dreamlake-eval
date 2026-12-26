"""One Dash run for each result. A problem with Dash is counted here and never raised."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import os
import re
from urllib.parse import quote
from uuid import uuid4

GIVE_UP = 3  # failures in a row; a server that is away must not slow every test down


def parse_project(value: str) -> tuple[str, str]:
    parts = value.split("/")
    if len(parts) != 2 or not all(re.fullmatch(r"[\w.-]+", part) and part.strip(".") for part in parts):
        raise ValueError(f"expected NAMESPACE/PROJECT, not {value!r}")
    return parts[0], parts[1]


def origin() -> dict:
    """Where this process runs. Only these variables are read: the others may hold secrets."""
    get = os.environ.get
    repository, run = get("GITHUB_REPOSITORY"), get("GITHUB_RUN_ID")
    github = f"{get('GITHUB_SERVER_URL', 'https://github.com')}/{repository}/actions/runs/{run}" if repository and run else None
    known = {"dreamlake_run": get("DREAMLAKE_RUN_URL"), "repository": repository,
             "commit": get("GITHUB_SHA"), "github_run": github}
    return {f"origin.{name}": value for name, value in known.items() if value}


def _client():
    try:
        from dreamlake_dash import Experiment
    except ImportError:
        try:
            from dreamlake import Experiment
        except ImportError:
            raise RuntimeError("install dreamlake-eval[dash]") from None
    return Experiment


def _segment(value: str) -> str:
    """A run or folder name. Braces and slashes have a meaning in a Dash prefix."""
    return re.sub(r"[^\w.,=\[\]-]+", "-", value).strip("-.")[-100:] or "tests"


class DashRuns:
    def __init__(self, project: str, suite: str):
        self.namespace, self.project = parse_project(project)
        self.suite, self.id = _segment(suite), str(uuid4())
        self.planned: int | None = None
        self.saved, self.lost, self.first_error = 0, 0, ""
        self._failures = 0

    def save(self, test: str, verdict: str, reason: str, *, task: str, seed=None, metrics: dict | None = None) -> str | None:
        """Save one result and return the address of its run, or ``None`` if Dash did not take it."""
        if self._failures >= GIVE_UP:
            self.lost += 1
            return None
        try:
            url = self._save(test, verdict, reason, task, seed, metrics)
        except (Exception, SystemExit) as error:
            self.lost += 1
            self._failures += 1
            self.first_error = self.first_error or " ".join(f"{type(error).__name__}: {error}".split())[:300]
            return None
        self.saved, self._failures = self.saved + 1, 0
        return url

    def _save(self, test, verdict, reason, task, seed, metrics) -> str:
        name = f"{self.saved + self.lost + 1:04d}-{_segment(test.rsplit('::', 1)[-1])}"
        params = {"test": test, "task": task, "verdict": verdict, "reason": reason, "evaluation.id": self.id, **origin()}
        if seed is not None:
            params["seed"] = seed
        if self.planned is not None:
            params["evaluation.planned"] = self.planned
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):  # its banners
            experiment = _client()(
                prefix=f"{self.namespace}/{self.project}/{self.suite}/{self.id[:8]}/{name}",
                tags=["dreamlake-eval", "evaluation"],
                metadata={"runner": "dreamlake-eval", "evaluation": self.id},
                root=None, url=os.environ.get("DREAMLAKE_REMOTE", "https://api.dreamlake.ai"))
            with experiment.run as run:
                run.params.set(**params)
                if metrics:
                    run.metrics("result").log(**metrics)
        if not experiment.id:
            raise RuntimeError("Dash gave no address")
        namespace, project, run_id = (quote(part, safe="") for part in (self.namespace, self.project, experiment.id))
        return f"https://dreamlake.ai/{namespace}/dash/{project}/{run_id}"

    def summary(self) -> str | None:
        where, total = f"{self.namespace}/{self.project}", self.saved + self.lost
        if self.lost:
            return f"Dash: {self.lost} of {total} results are not in {where}, the first: {self.first_error}"
        return f"Dash: {total} results in {where}" if total else None
