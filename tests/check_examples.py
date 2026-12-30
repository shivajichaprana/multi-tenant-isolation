"""Independent standard-library/native Terraform contracts."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests.tf_plan import plan  # noqa: E402


def main() -> None:
    values = json.loads((ROOT / "examples/scaffold.tfvars.json").read_text())
    report = plan(values)["scaffold"]
    assert report["execution_enabled"] is report["isolation_verified"] is False
    assert report["scope"] == "preview"
    print("Native declaration examples passed; execution disabled, isolation unverified.")


if __name__ == "__main__":
    main()
