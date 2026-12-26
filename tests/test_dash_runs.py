import json

import pytest

# Stands in for the Dash client: it writes each run to runs.jsonl, or fails.
CLIENT = '''
import json, os
from contextlib import contextmanager
from types import SimpleNamespace

class Experiment:
    def __init__(self, prefix, **options):
        self.record, self.id = {"prefix": prefix, "url": options["url"], "params": {}, "metrics": {}}, None

    @property
    @contextmanager
    def run(self):
        print("PRIVATE_BANNER")
        with open("tries", "a") as stream:
            stream.write(".")
        if os.environ.get("BROKEN") == "exit":
            raise SystemExit(7)
        if os.environ.get("BROKEN"):
            raise ConnectionError("no\\nnetwork")
        yield SimpleNamespace(
            params=SimpleNamespace(set=lambda **values: self.record["params"].update(values)),
            metrics=lambda _: SimpleNamespace(log=lambda **values: self.record["metrics"].update(values)))
        with open("runs.jsonl", "a+") as stream:
            stream.seek(0)
            self.id = str(len(stream.readlines()) + 1)
            stream.write(json.dumps(self.record) + "\\n")
'''
TESTS = '''
import pytest
@pytest.fixture
def broken_teardown():
    yield
    raise RuntimeError("broken")
@pytest.mark.parametrize("seed", [3, 4])
def test_lift(seed): assert seed == 3
@pytest.mark.parametrize("path", ["a/b {EXP.name}"])
def test_path(path): pass
def test_teardown(broken_teardown): pass
@pytest.mark.skip
def test_skip(): pass
@pytest.mark.xfail
def test_xfail(): assert False
@pytest.mark.xfail(strict=True)
def test_strict(): pass
'''
VERDICTS = [
    ("test_lift", 3, "passed", ""),
    ("test_lift", 4, "failed", "assertion_or_test_error"),
    ("test_path", None, "passed", ""),
    ("test_teardown", None, "inconclusive", "fixture_error"),
    ("test_skip", None, "not_evaluated", "skipped"),
    ("test_xfail", None, "inconclusive", "xfailed"),
    ("test_strict", None, "failed", "xpassed_strict"),
]
RECORD = ("--eval-output=out", "--eval-run-id=eval", "--eval-attempt-id=a1")


@pytest.fixture
def project(pytester, monkeypatch):
    for name in ("GITHUB_REPOSITORY", "GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_SERVER_URL", "DREAMLAKE_RUN_URL", "DREAMLAKE_REMOTE", "BROKEN"):
        monkeypatch.delenv(name, raising=False)
    pytester.makepyfile(dreamlake_dash=CLIENT, test_sim=TESTS)
    monkeypatch.setenv("PYTHONPATH", str(pytester.path))
    return pytester


def runs(pytester):
    path = pytester.path / "runs.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


@pytest.mark.parametrize("options", [(), RECORD], ids=["alone", "with-a-report"])
def test_every_test_is_one_run_with_its_verdict(project, monkeypatch, options):
    monkeypatch.setenv("DREAMLAKE_DASH", "team/arm")
    monkeypatch.setenv("GITHUB_REPOSITORY", "team/code")
    monkeypatch.setenv("GITHUB_RUN_ID", "7")
    monkeypatch.setenv("GITHUB_TOKEN", "PRIVATE_TOKEN")
    result = project.runpytest_subprocess(*options)
    assert result.ret == 1
    result.stdout.fnmatch_lines(["Dash: 7 results in team/arm"])
    result.stdout.no_fnmatch_line("*PRIVATE_BANNER*")
    found = runs(project)
    params = [run["params"] for run in found]
    assert [(p["task"], p.get("seed"), p["verdict"], p["reason"]) for p in params] == [
        ("test_sim.py::" + name, *rest) for name, *rest in VERDICTS]
    assert params[0]["test"] == "test_sim.py::test_lift[3]"
    assert {p["evaluation.planned"] for p in params} == {7}
    evaluation, = {p["evaluation.id"] for p in params}
    assert params[0]["origin.github_run"] == "https://github.com/team/code/actions/runs/7"
    assert "PRIVATE" not in json.dumps(found)
    prefixes = [run["prefix"] for run in found]
    assert prefixes[0] == f"team/arm/pytest/{evaluation[:8]}/0001-test_lift[3]"
    assert len(set(prefixes)) == 7 and not any("{" in p or p.count("/") != 4 for p in prefixes)
    if options:
        trials = json.loads((project.path / "out/eval.json").read_text())["trials"]
        assert [[a["uri"] for a in t["attempt"]["artifacts"]] for t in trials] == [
            [f"https://dreamlake.ai/team/dash/arm/{i}"] for i in range(1, 8)]


@pytest.mark.parametrize("options", [(), RECORD], ids=["alone", "with-a-report"])
@pytest.mark.parametrize("broken", ["error", "exit"])
@pytest.mark.parametrize("code", [0, 1])
def test_a_dash_failure_changes_no_verdict_and_no_exit_code(project, monkeypatch, options, broken, code):
    monkeypatch.setenv("BROKEN", broken)
    if code == 0:
        project.makepyfile(test_sim="import pytest\n@pytest.mark.parametrize('i', range(5))\ndef test_ok(i): pass")
    result = project.runpytest_subprocess("--dash=team/arm", "-Werror", "-p", "no:asyncio", *options)
    assert result.ret == code
    total = 7 if code else 5
    why = "ConnectionError: no network" if broken == "error" else "SystemExit: 7"
    result.stdout.fnmatch_lines([f"Dash: {total} of {total} results are not in team/arm, the first: {why}"])
    assert (project.path / "tries").read_text() == "..."  # it stops asking a server that is away
    if options:
        trials = json.loads((project.path / "out/eval.json").read_text())["trials"]
        found = [t["attempt"]["verdict"] for t in trials]
        assert found == ([row[2] for row in VERDICTS] if code else ["passed"] * 5)


def test_without_the_client_the_tests_still_pass(project):
    project.makepyfile(dreamlake_dash="raise ImportError()", dreamlake="raise ImportError()", test_sim="def test_ok(): pass")
    result = project.runpytest_subprocess("--dash=team/arm")
    assert result.ret == 0
    result.stdout.fnmatch_lines(["*install dreamlake-eval*dash*"])


def test_only_a_wrong_option_is_an_error(project, monkeypatch):
    project.makepyfile(test_sim="def test_ok(): pass")
    assert project.runpytest_subprocess("--dash=arm").ret == pytest.ExitCode.USAGE_ERROR
    monkeypatch.setenv("DREAMLAKE_DASH", "arm")
    result = project.runpytest_subprocess("-Werror", "-p", "no:asyncio")
    assert result.ret == 0
    result.stdout.fnmatch_lines(["DREAMLAKE_DASH is not used: *"])


def test_nothing_is_written_when_nobody_asks_or_nothing_runs(project, monkeypatch):
    project.runpytest_subprocess()
    monkeypatch.setenv("DREAMLAKE_DASH", "team/arm")
    project.runpytest_subprocess("--dash=")
    project.runpytest_subprocess("--collect-only")
    assert not (project.path / "tries").exists()


def test_selection_sets_the_plan_and_a_stop_leaves_a_gap(project):
    project.runpytest_subprocess("--dash=team/arm", "-x", "-k", "test_lift or test_path")
    assert [run["params"]["evaluation.planned"] for run in runs(project)] == [3, 3]


def test_a_recorded_verdict_and_metrics_are_kept_and_an_own_run_is_not_doubled(project):
    project.makepyfile(test_sim='''
def test_metric(eval_trial):
    eval_trial.metric("height_m", 0.5)
    eval_trial.verdict("failed")
def test_own(eval_trial):
    eval_trial.artifact("https://dreamlake.ai/team/dash/arm/mine", name="Dash run")
''')
    assert project.runpytest_subprocess("--dash=team/arm", *RECORD).ret == 0
    run, = runs(project)
    assert run["params"]["verdict"] == "failed" and run["metrics"] == {"height_m": 0.5}


def test_with_xdist_the_main_process_writes(project):
    pytest.importorskip("xdist")
    assert project.runpytest_subprocess("--dash=team/arm", "-n2").ret == 1
    params = [run["params"] for run in runs(project)]
    assert sorted((p["task"], p.get("seed") or 0, p["verdict"], p["reason"]) for p in params) == sorted(
        ("test_sim.py::" + name, seed or 0, *rest) for name, seed, *rest in VERDICTS)
    assert {p["evaluation.planned"] for p in params} == {7}
    assert len({p["evaluation.id"] for p in params}) == 1


def test_a_test_that_runs_again_is_one_run(project):
    pytest.importorskip("pytest_rerunfailures")
    project.makepyfile(test_sim='''
seen = []
def test_flaky():
    seen.append(1)
    assert len(seen) == 2
''')
    assert project.runpytest_subprocess("--dash=team/arm", "--reruns=1").ret == 0
    assert [run["params"]["verdict"] for run in runs(project)] == ["passed"]
