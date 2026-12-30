"""Disposable native Terraform plans; only output values may change."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def plan(values: dict[str, object], *, source: Path = ROOT, expected: int = 0) -> dict[str, Any]:
    environment = {k: v for k, v in os.environ.items() if not k.startswith("TF_")}
    environment.update(CHECKPOINT_DISABLE="1", TF_IN_AUTOMATION="1")
    with TemporaryDirectory(prefix="isolation-plan-") as temporary:
        root = Path(temporary)
        for file in source.glob("*.tf"):
            shutil.copy2(file, root / file.name)
        if (source / "models").is_dir():
            shutil.copytree(source / "models", root / "models")
        (root / "inputs.tfvars.json").write_text(json.dumps(values, allow_nan=False))

        def run(args: list[str]) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                ["terraform", *args],
                cwd=root,
                env=environment,
                text=True,
                capture_output=True,
                check=False,
                timeout=30,
            )

        initialized = run(["init", "-backend=false", "-input=false", "-no-color"])
        assert initialized.returncode == 0, "Disposable Terraform init failed."
        result = run(
            [
                "plan",
                "-input=false",
                "-refresh=false",
                "-lock=false",
                "-no-color",
                "-var-file=inputs.tfvars.json",
                "-out=result.tfplan",
            ]
        )
        assert result.returncode == expected, "Unexpected local plan status."
        if expected != 0:
            return {}
        shown = run(["show", "-json", "result.tfplan"])
        assert shown.returncode == 0
        report = json.loads(shown.stdout)
        assert not report.get("resource_changes")
        assert not report["configuration"].get("provider_config")
        return {name: row["value"] for name, row in report["planned_values"]["outputs"].items()}
