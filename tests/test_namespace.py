"""`dreamlake.evaluation` and `dreamlake_eval` must be one package under two names."""
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest

ROOT = Path(__file__).parents[1]
SUBMODULES = ["aggregate", "cli", "dash_runs", "model", "pytest_plugin", "workflow"]


def python(*args, path=()):
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(map(str, path))}
    return subprocess.run([sys.executable, *args], env=env, capture_output=True, text=True)


def test_public_names_are_the_same_objects():
    import dreamlake.evaluation
    import dreamlake_eval

    assert dreamlake.evaluation.__all__ == dreamlake_eval.__all__
    for name in [*dreamlake_eval.__all__, "__version__"]:
        assert getattr(dreamlake.evaluation, name) is getattr(dreamlake_eval, name)


def test_every_submodule_has_an_alias():
    assert sorted(p.stem for p in (ROOT / "src/dreamlake_eval").glob("*.py") if p.stem != "__init__") == SUBMODULES
    assert sorted(p.stem for p in (ROOT / "src/dreamlake/evaluation").glob("*.py") if p.stem != "__init__") == SUBMODULES


@pytest.mark.parametrize("name", SUBMODULES)
@pytest.mark.parametrize("order", [("dreamlake.evaluation", "dreamlake_eval"), ("dreamlake_eval", "dreamlake.evaluation")])
def test_submodules_are_not_loaded_twice(name, order):
    first, second = (f"{package}.{name}" for package in order)
    code = (f"import sys, {first}, {second}\n"
            f"assert {first} is {second}\n"
            f"assert sys.modules['{first}'] is sys.modules['{second}']\n"
            f"from dreamlake.evaluation import {name}\n"
            f"assert {name} is dreamlake_eval.{name}\n")
    result = python("-c", code)
    assert result.returncode == 0, result.stderr


def test_command_line_module_runs_under_both_names():
    for package in ("dreamlake_eval", "dreamlake.evaluation"):
        result = python("-m", f"{package}.cli", "--help")
        assert result.returncode == 0, result.stderr
        assert "usage: dreamlake-eval" in result.stdout


def test_plugin_is_registered_once(pytester):
    pytester.makeconftest("""
        import dreamlake.evaluation.pytest_plugin as plugin

        def pytest_configure(config):
            names = [name for name, value in config.pluginmanager.list_name_plugin() if value is plugin]
            assert names == ["dreamlake_eval"]
    """)
    pytester.makepyfile("def test_one(eval_trial): eval_trial.metric('n', 1)")
    result = pytester.runpytest_subprocess("--eval-output", "out", "--eval-run-id", "r", "--eval-attempt-id", "a")
    result.assert_outcomes(passed=1)


@pytest.fixture(scope="module")
def wheel(tmp_path_factory):
    out = tmp_path_factory.mktemp("dist")
    result = python("-m", "build", "--wheel", "--outdir", str(out), str(ROOT))
    assert result.returncode == 0, result.stdout + result.stderr
    return next(out.glob("*.whl"))


def test_wheel_does_not_own_the_dreamlake_package(wheel, tmp_path):
    with zipfile.ZipFile(wheel) as archive:
        names = [name for name in archive.namelist() if name.startswith("dreamlake/")]
        archive.extractall(tmp_path / "site")
    assert sorted(names) == sorted(f"dreamlake/evaluation/{name}.py" for name in ["__init__", *SUBMODULES])

    # Without the `dreamlake` package.
    # -S leaves out this environment's own copy of both packages.
    check = "import dreamlake.evaluation as e, dreamlake_eval, dreamlake; assert e.Recorder is dreamlake_eval.Recorder; "
    alone = python("-S", "-c", check + "assert dreamlake.__file__ is None", path=[tmp_path / "site"])
    assert alone.returncode == 0, alone.stderr

    # With it: both write to the same folder.
    (tmp_path / "site/dreamlake/__init__.py").write_text("REGULAR = True\n")
    beside = python("-S", "-c", check + "assert dreamlake.REGULAR", path=[tmp_path / "site"])
    assert beside.returncode == 0, beside.stderr
