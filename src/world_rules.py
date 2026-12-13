"""space-colony-boundary v0.1 (docs/format-spec.md)."""
import math
import re

from .validator_core import array, cli, number, record, scalar


def fixed(value):
    kind = str if isinstance(value, str) else number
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
    elif match[2] not in ("0", "1"):
        report.warnings.append(f"warning {path} newer minor version {value}")


nonempty = scalar(str, (bool, "invalid-value", "non-empty string"))
identifier = pattern(r"[a-z0-9]+(-[a-z0-9]+)*", "invalid-id-format")
nonnegative = (lambda x: x >= 0, "value-out-of-range", ">= 0")
positive = scalar(number, (lambda x: x > 0, "value-out-of-range", "> 0"))
channel = scalar(number, (lambda x: 0 <= x <= 1, "value-out-of-range", "[0, 1]"))
vector = array(scalar(number), length=3)


def is_vector(value):
    return isinstance(value, list) and len(value) == 3 and all(map(number, value))


def unit_vector(report, path, value):
    vector(report, path, value)
    if is_vector(value):
        # Short-circuit huge integers before conversion to floating point.
        if any(abs(x) > 1 and type(x) is int for x in value) or not math.isclose(
            math.hypot(*value), 1
        ):
            report.error("invalid-value", path, "unit vector", value)


def bounds(report, path, value):
    record({"min": vector, "max": vector})(report, path, value)
    if isinstance(value, dict) and all(is_vector(value.get(k)) for k in ("min", "max")):
        for i, (low, high) in enumerate(zip(value["min"], value["max"])):
            if low >= high:
                report.error("bounds-inverted", f"{path}.min[{i}]", f"< {high}", low)


def mirror(report, path, item, key, prefix):
    if isinstance(item.get("id"), str) and isinstance(item.get(key), str):
        expected = prefix + item["id"]
        if item[key] != expected:
            report.error("name-mismatch", f"{path}.{key}", expected, item[key])


def spawn(report, path, item):
    record(dict(id=identifier, position=vector, yawDeg=scalar(number),
                emptyName=scalar(str)))(report, path, item)
    if isinstance(item, dict):
        mirror(report, path, item, "emptyName", "SPAWN_")


SHAPES = {
    "mesh": dict(objectName=scalar(str), convex=scalar(bool)),
    "box": dict(center=vector, size=array(positive, length=3), rotationEulerDeg=vector),
    "capsule": dict(center=vector, radius=positive, height=positive, axis=scalar(str)),
    "sphere": dict(center=vector, radius=positive),
}


def collider(report, path, item):
    kind = item.get("kind") if isinstance(item, dict) else None
    fields = dict(id=identifier, kind=enum(*SHAPES), walkable=scalar(bool))
    if isinstance(kind, str):
        fields.update(SHAPES.get(kind, {}))
    # §7 leaves fields not needed by this kind unspecified.
    record(fields, allow_extra=True)(report, path, item)
    if kind == "mesh":
        mirror(report, path, item, "objectName", "COL_")


def budget(limit):
    return scalar(int, nonnegative, (lambda x: x <= limit, "budget-exceeded", f"<= {limit}"))


generation = record(dict(
    id=nonempty, generator=nonempty, generatorVersion=nonempty,
    blenderVersion=nonempty, seed=scalar(int), parameters=scalar(dict),
    exporter=record(dict(format=fixed("fbx"), kwargs=scalar(dict))),
    modelFile=nonempty, modelSha256=pattern("[0-9a-f]{64}"),
))

collections = {
    "modules": record(dict(
        id=identifier, objectName=pattern(r"(MOD_|INT_|EXT_)[\s\S]*"),
        zone=scalar(str), pivot=vector, triangles=scalar(int, nonnegative),
        static=scalar(bool),
    )),
    "materials": record(dict(
        name=nonempty, baseColor=array(channel, length=4), metallic=channel,
        roughness=channel, doubleSided=scalar(bool), textures=scalar(list),
    )),
    "spawns": spawn,
    "colliders": collider,
    "zones": record(
        dict(id=identifier, bounds=bounds, up=unit_vector,
             gravityMode=enum("unity-down", "radial-fiction")),
        optional=dict(audio=record(dict(role=scalar(str))), lights=array(scalar(str))),
    ),
    "lights": record(dict(
        id=identifier, type=scalar(str), position=vector, color=array(channel, length=3),
        intensity=scalar(number, nonnegative), rangeM=positive, mode=enum("baked", "realtime"),
    )),
}

structure = record(dict(
    schema=fixed("space-colony-boundary"), schemaVersion=version, generation=generation,
    frame=record(dict(units=fixed("metre"), up=fixed("+Y"), forward=fixed("+Z"),
                      handedness=fixed("left"), origin=nonempty)),
    scaleReference=record(dict(humanHeightM=fixed(1.7), doorHeightM=positive)),
    bounds=bounds,
    expected=record(dict(triangleCount=budget(150_000), rendererCount=budget(64),
                         materialSlots=budget(16), colliderTriangles=budget(20_000))),
    worldHints=record(dict(respawnHeightY=scalar(number), spawnOrder=scalar(str),
                           mirrors=scalar(list), portals=scalar(list))),
    **{name: array(rule) for name, rule in collections.items()},
), allow_extra=True)


def objects(data, name):
    items = data.get(name)
    if isinstance(items, list):
        for index, item in enumerate(items):
            if isinstance(item, dict):
                yield f"$.{name}[{index}]", item


def references(report, data):
    ids = {}
    for name in collections:
        key = "name" if name == "materials" else "id"
        seen = ids[name] = set()
        for path, item in objects(data, name):
            value = item.get(key)
            if isinstance(value, str):
                if value in seen:
                    report.error("duplicate-id", f"{path}.{key}", f"unique {key}", value)
                seen.add(value)

    def check(path, value, target):
        if isinstance(data.get(target), list) and isinstance(value, str) and value not in ids[target]:
            report.error("dangling-reference", path, f"existing {target}[].id", value)

    for path, module in objects(data, "modules"):
        check(f"{path}.zone", module.get("zone"), "zones")
    for path, zone in objects(data, "zones"):
        if isinstance(zone.get("lights"), list):
            for i, light in enumerate(zone["lights"]):
                check(f"{path}.lights[{i}]", light, "lights")


def walkable(report, data):
    zones = data.get("zones")
    if not isinstance(zones, list):
        return
    boxes = []
    for _, zone in objects(data, "zones"):
        box = zone.get("bounds")
        if isinstance(box, dict) and is_vector(box.get("min")) and is_vector(box.get("max")):
            axes = list(zip(box["min"], box["max"]))
            if all(low < high for low, high in axes):
                boxes.append(axes)
    # An invalid box might contain the spawn. Avoid a speculative second error.
    if len(boxes) != len(zones):
        return
    for path, spawn_item in objects(data, "spawns"):
        point = spawn_item.get("position")
        if is_vector(point) and not any(
            all(low <= x <= high for x, (low, high) in zip(point, axes))
            for axes in boxes
        ):
            report.error("spawn-outside-walkable", f"{path}.position", "inside a zone", point)


def validate(report, path, data):
    structure(report, path, data)
    if not isinstance(data, dict):
        return
    references(report, data)
    walkable(report, data)
    materials = data.get("materials")
    if isinstance(materials, list) and len(materials) > 8:
        report.error("budget-exceeded", "$.materials", "<= 8", len(materials))
    spawns = data.get("spawns")
    if isinstance(spawns, list) and len(spawns) < 2:
        report.error("spawn-count", "$.spawns", ">= 2", len(spawns))

    hints, box = data.get("worldHints"), data.get("bounds")
    if isinstance(hints, dict) and isinstance(box, dict) and is_vector(box.get("min")):
        height = hints.get("respawnHeightY")
        limit = box["min"][1] - 5
        if number(height) and height > limit:
            report.error("respawn-too-high", "$.worldHints.respawnHeightY", f"<= {limit}", height)


if __name__ == "__main__":
    raise SystemExit(cli(validate))
