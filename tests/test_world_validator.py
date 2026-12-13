import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from src.validator_core import Report
from src.world_rules import respawn_height, validate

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
    assert len(VALID) == 4
    assert len(CASES) == 19
    assert sorted(name for name, _, _ in CASES) == sorted(p.name for p in INVALID.glob("*.json"))


@pytest.mark.parametrize("path", VALID, ids=lambda p: p.stem)
def test_valid(path):
    result = run_cli(path)
    assert result.returncode == 0, result.stderr + result.stdout
    assert not result.stdout
    assert not result.stderr


@pytest.mark.parametrize("name,code,path", CASES)
def test_invalid(name, code, path):
    result = run_cli(INVALID / name)
    assert result.returncode == 1, result.stderr
    prefix, expected, actual = re.split(r" expected=| actual=", result.stdout.strip())
    assert prefix == f"{code} {path}"
    assert expected and actual and expected != actual
    assert len(result.stdout.splitlines()) == 1


@pytest.fixture
def world():
    return json.loads(VALID[0].read_text(encoding="utf-8"))


def check(data):
    report = Report()
    validate(report, "$", data)
    return report


def test_respawn(world):
    assert respawn_height(world["bounds"]) == pytest.approx(-57.45)
    world["bounds"]["min"][1] = -0.25
    assert respawn_height(world["bounds"]) == -10.25


@pytest.mark.parametrize("rotation", [[0, 0, 0], [0]*4, [1]*4, [0, 0, False, 1], "yaw"])
def test_invalid_rotation(world, rotation):
    world["spawns"][0]["rotation"] = rotation
    assert any("$.spawns[0].rotation" in e for e in check(world).errors)


def test_deck_edges_and_rotation(world):
    world["spawns"][0].update(position=[-650, 0, 0], rotation=[0, 0.70710678, 0, 0.70710678])
    world["spawns"][1]["position"] = [650, 0.5, 0]
    assert not check(world).errors


@pytest.mark.parametrize("position", [[0, -0.01, 0], [0, 0.501, 0], [651, 0, 0], [0, 0, -48]])
def test_outside_deck(world, position):
    world["spawns"][0]["position"] = position
    assert check(world).errors[0].startswith("spawn-outside-walkable ")


@pytest.mark.parametrize("key,index,value", [
    ("min", 0, -649), ("min", 1, 0), ("min", 2, -260.001), ("max", 2, 357.501),
])
def test_ring(world, key, index, value):
    world["bounds"][key][index] = value
    assert any(f"$.bounds.{key}[{index}]" in e for e in check(world).errors)


def test_z_limits_inclusive(world):
    # Outer radius 650 m, no structures flag.
    world["bounds"]["min"][2] = -260
    world["bounds"]["max"][2] = 357.5
    assert not check(world).errors


def test_new_minor(world):
    world["schemaVersion"] = "0.3.0"
    report = check(world)
    assert not report.errors
    assert len(report.warnings) == 1


def test_golden():
    data = json.loads((FIXTURES / "golden.colony.json").read_text(encoding="utf-8"))
    assert check(data) == Report()
    data["markers"].pop()
    assert check(data).errors[0].startswith("marker-count $.markers ")


def test_world_requires_zone_and_floor(world):
    world.update(zones=[], colliders=[])
    assert {e.split()[0] for e in check(world).errors} == {"zone-count", "missing-walkable"}
