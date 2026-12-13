import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from src.validator_core import Report
from src.world_rules import collider, spawn

FIXTURES = Path(__file__).parent / "fixtures"
VALID = sorted((FIXTURES / "valid").glob("*.json"))
INVALID = FIXTURES / "invalid"
CASES = re.findall(
    r"^\| (invalid-\S+\.json) \| `([^`]+)` \| `([^`]+)`",
    (INVALID / "manifest.md").read_text(encoding="utf-8"),
    re.MULTILINE,
)


def run_cli(path):
    return subprocess.run(
        [sys.executable, "-m", "src.world_rules", str(path)],
        cwd=FIXTURES.parents[1], capture_output=True, text=True,
    )


def test_fixture_coverage():
    assert len(VALID) == 3
    assert len(CASES) == 18
    assert sorted(name for name, _, _ in CASES) == sorted(p.name for p in INVALID.glob("*.json"))


@pytest.mark.parametrize("path", VALID, ids=lambda p: p.stem)
def test_valid(path):
    result = run_cli(path)
    assert result.returncode == 0, result.stderr + result.stdout
    assert not result.stdout


@pytest.mark.parametrize("name,code,path", CASES)
def test_invalid(name, code, path):
    result = run_cli(INVALID / name)
    assert result.returncode == 1, result.stderr
    prefix, expected, actual = re.split(r" expected=| actual=", result.stdout.strip())
    assert prefix == f"{code} {path}"
    assert expected and actual and expected != actual
    assert len(result.stdout.splitlines()) == 1


def test_both_mirror_mismatches():
    # Use existing IDs from other entries without changing either fixture object.
    data = json.loads(VALID[0].read_text(encoding="utf-8"))
    spawns, colliders = data["spawns"], data["colliders"]
    report = Report()
    spawn(report, "$.spawns[0]", dict(spawns[0], id=spawns[1]["id"]))
    collider(report, "$.colliders[0]", dict(colliders[0], id=colliders[1]["id"]))
    assert len(report.errors) == 2
    assert report.errors[0].startswith("name-mismatch $.spawns[0].emptyName ")
    assert report.errors[1].startswith("name-mismatch $.colliders[0].objectName ")
