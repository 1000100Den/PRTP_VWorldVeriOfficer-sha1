"""space-colony-boundary v0.2 (docs/format-spec.md)."""
import math
import re

from .validator_core import array, cli, number, record, scalar


def fixed(value):
    kind = type(value)
    return scalar(kind, (lambda x: x == value, "invalid-value", value))


def enum(*choices):
    return scalar(str, (choices.__contains__, "invalid-enum", choices))


def pattern(regex, code="invalid-format"):
    return scalar(str, (re.compile(regex).fullmatch, code, regex))


def version(report, path, value):
    part = r"(0|[1-9][0-9]*)"
    if not isinstance(value, str):
        report.error("type-mismatch", path, "string", value)
        return
    match = re.fullmatch(r"\.".join([part] * 3), value)
    if not match:
        report.error("invalid-format", path, "MAJOR.MINOR.PATCH", value)
    elif match[1] != "0":
        report.error("unsupported-version", path, "0.x.y", value)
    elif match[2] not in ("0", "1", "2"):
        report.warnings.append(f"warning {path} newer minor version {value}")


nonempty = scalar(str, (bool, "invalid-value", "non-empty string"))
nonnegative = (lambda x: x >= 0, "value-out-of-range", ">= 0")
positive = scalar(number, (lambda x: x > 0, "value-out-of-range", "> 0"))
channel = scalar(number, (lambda x: 0 <= x <= 1, "value-out-of-range", "[0, 1]"))
vector = array(scalar(number), length=3)


def is_vector(value):
    return isinstance(value, list) and len(value) == 3 and all(map(number, value))


def identifier(prefix):
    return pattern(prefix + "_[A-Z0-9_]+", "invalid-id-format")


def quaternion(report, path, value):
    array(scalar(number), length=4)(report, path, value)
    if isinstance(value, list) and len(value) == 4 and all(map(number, value)):
        # Avoid converting arbitrarily large JSON integers to floats.
        if any(abs(x) > 2 for x in value) or not math.isclose(
            math.hypot(*value), 1, abs_tol=1e-6
        ):
            report.error("invalid-value", path, "unit quaternion [x,y,z,w]", value)


def budget(limit):
    return scalar(int, nonnegative, (lambda x: x <= limit, "budget-exceeded", f"<= {limit}"))


count = scalar(int, nonnegative)
SHAPES = {
    "mesh": dict(position=vector, walkable=scalar(bool), triangles=budget(2000)),
    "box": dict(center=vector, size=array(positive, length=3), rotation=quaternion),
}


def collider(report, path, item):
    kind = item.get("type") if isinstance(item, dict) else None
    fields = dict(id=identifier("COL"), type=enum(*SHAPES))
    known = isinstance(kind, str) and kind in SHAPES
    if known:
        fields.update(SHAPES[kind])
    record(fields, allow_extra=not known)(report, path, item)


collections = {
    "modules": record(dict(id=identifier("(MOD|INT|EXT)"), position=vector,
                           material=nonempty, triangles=count)),
    "materials": record(dict(id=identifier("MAT"), color=array(channel, length=3),
                             shader=fixed("unlit"), vertexColor=fixed("AO"), doubleSided=fixed(False))),
    "spawns": record(dict(id=identifier("SPAWN"), position=vector, rotation=quaternion)),
    "colliders": collider,
    "zones": record(dict(id=identifier("ZONE"), position=vector)),
    "markers": record(dict(id=identifier("MARK"), position=vector)),
}

structure = record(dict(
    schema=fixed("space-colony-boundary"), schemaVersion=version,
    modelFile=enum("colony.fbx", "golden.fbx"), modelSha256=pattern("[0-9a-f]{64}"),
    root=fixed("COLONY_ROOT"), gravityMode=enum("unity-down"),
    generation=record(dict(generator=nonempty, version=nonempty, blenderVersion=nonempty,
                           seed=scalar(int), parameters=scalar(dict), exporter=scalar(dict))),
    bounds=record(dict(min=vector, max=vector)),
    expected=record(dict(objects=count, triangles=budget(150_000), renderers=budget(64),
                         slots=budget(16), materials=budget(12), colliderTriangles=budget(20_000),
                         largestProxy=budget(2000))),
    textures=array(pattern(r".+\.png")),
    **{name: array(rule) for name, rule in collections.items()},
), allow_extra=True)


def objects(data, name):
    items = data.get(name)
    if isinstance(items, list):
        for index, item in enumerate(items):
            if isinstance(item, dict):
                yield f"$.{name}[{index}]", item


def references(report, data):
    ids = set()
    for name in collections:
        for path, item in objects(data, name):
            value = item.get("id")
            if isinstance(value, str):
                if value in ids:
                    report.error("duplicate-id", f"{path}.id", "unique id", value)
                ids.add(value)

    if isinstance(data.get("materials"), list):
        materials = {m["id"] for _, m in objects(data, "materials") if isinstance(m.get("id"), str)}
        for path, module in objects(data, "modules"):
            value = module.get("material")
            if isinstance(value, str) and value not in materials:
                report.error("dangling-reference", f"{path}.material", "existing materials[].id", value)


def respawn_height(bounds):
    return bounds["min"][1] - 10


def geometry(report, data, golden):
    box = data.get("bounds")
    if not isinstance(box, dict) or not all(is_vector(box.get(k)) for k in ("min", "max")):
        return
    low, high = box["min"], box["max"]
    inverted = False
    for i, (a, b) in enumerate(zip(low, high)):
        if a >= b:
            inverted = True
            report.error("bounds-inverted", f"$.bounds.min[{i}]", f"< {b}", a)
    if inverted or golden:
        return

    if low[0] != -high[0]:
        report.error("invalid-value", "$.bounds.min[0]", -high[0], low[0])
    if not 400 <= high[0] <= 900:
        report.error("value-out-of-range", "$.bounds.max[0]", "[400, 900]", high[0])
    else:
        # Allow for solar panels on -Z and the reflector on +Z.
        outer_radius = high[0]
        z_min, z_max = -0.4 * outer_radius, 0.55 * outer_radius
        for key, z in (("min", low[2]), ("max", high[2])):
            if not z_min - 1e-6 <= z <= z_max + 1e-6:
                report.error("value-out-of-range", f"$.bounds.{key}[2]", f"[{z_min}, {z_max}]", z)

    height = respawn_height(box)
    if height >= -5:
        report.error("respawn-too-high", "$.bounds.min[1]", "derived respawn < -5", height)
    elif low[1] >= 0:
        report.error("invalid-value", "$.bounds.min[1]", "< 0", low[1])

    # An invalid deck bound would produce secondary errors for every spawn.
    if low[1] >= 0:
        return
    for path, spawn in objects(data, "spawns"):
        point = spawn.get("position")
        if is_vector(point) and not (
            0 <= point[1] <= 0.5 and all(a <= x <= b for a, x, b in zip(low, point, high))
        ):
            report.error("spawn-outside-walkable", f"{path}.position", "inside bounds, 0 <= y <= 0.5", point)


def validate(report, path, data):
    structure(report, path, data)
    if not isinstance(data, dict):
        return
    references(report, data)
    golden = data.get("modelFile") == "golden.fbx"
    geometry(report, data, golden)
    materials = data.get("materials")
    if isinstance(materials, list) and len(materials) > 12:
        report.error("budget-exceeded", "$.materials", "<= 12", len(materials))

    if golden:
        markers = data.get("markers")
        if isinstance(markers, list) and len(markers) < 5:
            report.error("marker-count", "$.markers", ">= 5", len(markers))
        return
    spawns = data.get("spawns")
    if isinstance(spawns, list) and len(spawns) < 2:
        report.error("spawn-count", "$.spawns", ">= 2", len(spawns))
    if data.get("zones") == []:
        report.error("zone-count", "$.zones", ">= 1", 0)
    if isinstance(data.get("colliders"), list) and not any(
        c.get("type") == "mesh" and c.get("walkable") is True for _, c in objects(data, "colliders")
    ):
        report.error("missing-walkable", "$.colliders", ">= 1 walkable mesh", 0)


if __name__ == "__main__":
    raise SystemExit(cli(validate))
