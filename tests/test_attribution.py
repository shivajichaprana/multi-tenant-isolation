from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

from attribution.allocate import allocate, read_input
from tests.tf_plan import ROOT, plan


def source(weights: dict[str, int], total: int) -> dict[str, object]:
    return {
        "version": 1,
        "scope": "preview",
        "environment": "sandbox",
        "basis": "cpu_millicores",
        "total_units": total,
        "tenant_weights": weights,
        "execution_enabled": False,
        "evidence_verified": False,
    }


def run(weights: dict[str, int], total: int) -> dict[str, object]:
    return allocate(
        source(weights, total), scope="preview", environment="sandbox", tenant_keys=list(weights)
    )


@pytest.mark.parametrize(
    "weights",
    [
        {"alpha": 1, "beta": 1, "gamma": 1},
        {"alpha": 0, "beta": 3},
        {"alpha": 1, "beta": 999999999},
        {"alpha": 10**9, "beta": 10**9},
    ],
)
@pytest.mark.parametrize("total", [0, 1, 2, 101, 10**9])
def test_exact_total_nonnegative_and_deterministic(weights: dict[str, int], total: int) -> None:
    result = run(weights, total)
    rows = result["tenants"]
    assert isinstance(rows, dict)
    assert sum(row["allocated_units"] for row in rows.values()) == total
    for key, row in rows.items():
        assert row["allocated_units"] >= 0
        if weights[key] == 0:
            assert row["allocated_units"] == 0
    assert result == run(dict(reversed(list(weights.items()))), total)
    assert (
        result["billing_observed"]
        is result["execution_enabled"]
        is result["evidence_verified"]
        is False
    )


def test_lexical_remainder_ties_and_no_effects() -> None:
    data = source({"gamma": 1, "beta": 1, "alpha": 1}, 2)
    before = copy.deepcopy(data)
    result = allocate(
        data, scope="preview", environment="sandbox", tenant_keys=["alpha", "beta", "gamma"]
    )
    rows = result["tenants"]
    assert isinstance(rows, dict)
    assert [rows[key]["allocated_units"] for key in ["alpha", "beta", "gamma"]] == [1, 1, 0]
    assert data == before
    assert run({}, 0)["tenants"] == {}
    with pytest.raises(ValueError):
        run({}, 1)
    with pytest.raises(ValueError):
        run({"alpha": 0}, 1)


@pytest.mark.parametrize(
    "field,value",
    [
        ("version", True),
        ("scope", "other"),
        ("environment", "test"),
        ("basis", "unknown"),
        ("total_units", -1),
        ("total_units", 10**9 + 1),
        ("total_units", True),
        ("total_units", 1.0),
        ("execution_enabled", True),
        ("evidence_verified", True),
        ("tenant_weights", {"other": 1}),
        ("tenant_weights", {"alpha": -1}),
        ("tenant_weights", {"alpha": 1.0}),
        ("tenant_weights", {"alpha": True}),
    ],
)
def test_invalid_or_unbound_input(field: str, value: object) -> None:
    data = source({"alpha": 1}, 1)
    data[field] = value
    with pytest.raises(ValueError):
        allocate(data, scope="preview", environment="sandbox", tenant_keys=["alpha"])


def test_expected_catalog_and_shape_guards() -> None:
    data = source({"alpha": 1}, 1)
    for keys in [[], ["alpha", "alpha"], ["bad/name"]]:
        with pytest.raises(ValueError):
            allocate(data, scope="preview", environment="sandbox", tenant_keys=keys)
    for changed in [{}, {**data, "extra": 1}, {"outputs": data}]:
        with pytest.raises(ValueError):
            allocate(changed, scope="preview", environment="sandbox", tenant_keys=["alpha"])


@pytest.mark.parametrize(
    "basis,weight", [("cpu_millicores", 500), ("memory_mib", 512), ("pods", 1)]
)
def test_native_plan_round_trip(basis: str, weight: int) -> None:
    raw = plan(
        {"tenant_keys": ["alpha", "beta"], "synthetic_cost_units": 101, "allocation_basis": basis}
    )["attribution_plan"]
    assert raw["tenant_weights"] == {"alpha": weight, "beta": weight}
    result = allocate(raw, scope="preview", environment="sandbox", tenant_keys=["alpha", "beta"])
    rows = result["tenants"]
    assert isinstance(rows, dict)
    assert rows["alpha"]["allocated_units"] == 51 and rows["beta"]["allocated_units"] == 50


@pytest.mark.parametrize(
    "values",
    [
        {"synthetic_cost_units": -1},
        {"synthetic_cost_units": 1.5},
        {"synthetic_cost_units": 1000000001},
        {"allocation_basis": "unknown"},
        {"synthetic_cost_units": 1},
    ],
)
def test_native_invalid_cost_and_basis(values: dict[str, object]) -> None:
    plan(values, expected=1)


def test_cli_strict_reader_and_unchanged_file(tmp_path: Path) -> None:
    path = tmp_path / "input with spaces.json"
    path.write_text(json.dumps(source({"alpha": 1}, 1)))
    before = path.read_bytes()
    command = [
        sys.executable,
        "-m",
        "attribution.allocate",
        str(path),
        "--scope",
        "preview",
        "--environment",
        "sandbox",
        "--tenants",
        "alpha",
    ]
    result = subprocess.run(
        command, cwd=ROOT, capture_output=True, text=True, timeout=10, check=False
    )
    assert result.returncode == 0 and json.loads(result.stdout)["total_units"] == 1
    assert path.read_bytes() == before
    for payload in [b'{"version":1,"version":1}', b"NaN", b"1.0", b"{", b"\xff"]:
        path.write_bytes(payload)
        with pytest.raises(ValueError):
            read_input(path)
        result = subprocess.run(
            command, cwd=ROOT, capture_output=True, text=True, timeout=10, check=False
        )
        assert result.returncode == 2 and result.stdout == ""
        assert result.stderr == "Cannot allocate supported local attribution input.\n"
