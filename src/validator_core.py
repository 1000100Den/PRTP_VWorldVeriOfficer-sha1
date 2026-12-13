"""JSON validation primitives. Rules receive (report, path, value)."""
import argparse
import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def error(self, code, path, expected, actual):
        self.errors.append(f"{code} {path} expected={expected!r} actual={actual!r}")


def number(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


def scalar(kind, *checks):
    def validate(report, path, value):
        if kind is number:
            matches = number(value)
        else:
            matches = type(value) is kind
        if not matches:
            report.error("type-mismatch", path, kind.__name__, value)
            return
        for predicate, code, expected in checks:
            if not predicate(value):
                report.error(code, path, expected, value)
    return validate


def member(path, key):
    return f"{path}.{key}" if key.isidentifier() else f"{path}[{key!r}]"


def record(required, optional=None, *, allow_extra=False):
    fields = {**required, **(optional or {})}

    def validate(report, path, value):
        if not isinstance(value, dict):
            report.error("type-mismatch", path, "object", value)
            return
        for key in required:
            if key not in value:
                report.error("missing-required", member(path, key), "present", "missing")
        for key, item in value.items():
            if key in fields:
                fields[key](report, member(path, key), item)
            elif not allow_extra:
                report.error("unknown-key", member(path, key), "absent", item)
    return validate


def array(rule, *, length=None):
    def validate(report, path, value):
        if not isinstance(value, list):
            report.error("type-mismatch", path, "array", value)
            return
        if length is not None and len(value) != length:
            report.error("type-mismatch", path, f"length {length}", len(value))
        for i, item in enumerate(value):
            rule(report, f"{path}[{i}]", item)
    return validate


def nonfinite_values(value, path):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from nonfinite_values(item, member(path, key))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from nonfinite_values(item, f"{path}[{index}]")
    elif isinstance(value, float) and not math.isfinite(value):
        yield path, value


def parse(text, rule):
    report = Report()
    # Python accepts non-JSON constants. Locate them even in opaque fields,
    # while preserving the vector type errors required by the format.
    constants = []

    def constant(token):
        constants.append(token)
        return float(token)

    try:
        data = json.loads(text, parse_constant=constant)
    except (ValueError, RecursionError) as exc:
        report.error("invalid-format", "$", "JSON", str(exc))
    else:
        rule(report, "$", data)
        if constants:
            for path, value in nonfinite_values(data, "$"):
                if not any(msg.startswith(f"type-mismatch {path} ") for msg in report.errors):
                    report.error("invalid-format", path, "JSON number", value)
    return report


def cli(rule):
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        text = args.file.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        report = Report()
        report.error("invalid-format", "$", "readable UTF-8 file", str(exc))
    else:
        report = parse(text, rule)
    for message in report.warnings:
        print(message, file=sys.stderr)
    for message in report.errors:
        print(message)
    return int(bool(report.errors))
