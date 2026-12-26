import pytest

pytest_plugins = ["pytester"]


@pytest.fixture(autouse=True)
def no_dash(monkeypatch):
    """The tests of this repository never write to a real Dash project."""
    monkeypatch.delenv("DREAMLAKE_DASH", raising=False)
