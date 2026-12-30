import pytest

from tests.tf_plan import plan


def test_default_is_nonproduction_and_disabled() -> None:
    assert plan({})["scaffold"] == {
        "scope": "preview",
        "environment": "sandbox",
        "execution_enabled": False,
        "isolation_verified": False,
    }


@pytest.mark.parametrize(
    "scope", ["prod", "production", "live", "Bad", "a--b", "a-", "a" * 13, "a\n"]
)
def test_bad_scope(scope: str) -> None:
    plan({"scope": scope}, expected=1)


@pytest.mark.parametrize("environment", ["production", "staging", "", "Sandbox"])
def test_bad_environment(environment: str) -> None:
    plan({"environment": environment}, expected=1)
