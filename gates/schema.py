"""A small JSON Schema (draft 2020-12) validator for Blueprint's own schema.

The gates use only Python's standard library, so this validates the subset of
JSON Schema that spec/design_spec.schema.json uses. A keyword outside that
subset raises an error instead of being ignored, so the schema can't use a
check this validator would silently skip. The tests compare it with the
`jsonschema` package when that is installed.
"""
from __future__ import annotations

import re
from typing import Any

ANNOTATIONS = {"$schema", "$id", "$comment", "$defs", "title", "description", "default", "examples"}
KEYWORDS = {"type", "properties", "required", "additionalProperties", "propertyNames", "items", "minItems",
            "maxItems", "enum", "const", "pattern", "minimum", "maximum", "exclusiveMinimum", "$ref", "anyOf"}

TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "boolean": lambda v: isinstance(v, bool),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool)
    or (isinstance(v, float) and v.is_integer()),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "null": lambda v: v is None,
}


class SchemaError(Exception):
    """The schema itself uses something this validator does not support."""


def _path(parts: list) -> str:
    out = ""
    for p in parts:
        out += f"[{p}]" if isinstance(p, int) else (f".{p}" if out else str(p))
    return out or "(root)"


def _same(a: Any, b: Any) -> bool:
    """JSON equality: 1 == 1.0, but True != 1."""
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    return a == b


class Validator:
    def __init__(self, schema: dict):
        self.root = schema

    def resolve(self, ref: str) -> dict:
        if not ref.startswith("#/"):
            raise SchemaError(f"only local $ref is supported: {ref}")
        node: Any = self.root
        for part in ref[2:].split("/"):
            if not isinstance(node, dict) or part not in node:
                raise SchemaError(f"$ref does not resolve: {ref}")
            node = node[part]
        return node

    def errors(self, value: Any, schema: dict | bool | None = None, path: list | None = None) -> list[tuple[str, str]]:
        schema = self.root if schema is None else schema
        path = path or []
        if schema is True:
            return []
        if schema is False:
            return [(_path(path), "is not allowed here")]
        unknown = set(schema) - KEYWORDS - ANNOTATIONS
        if unknown:
            raise SchemaError(f"unsupported keyword(s) {sorted(unknown)} at schema for {_path(path)}")

        out: list[tuple[str, str]] = []
        where = _path(path)

        if "$ref" in schema:
            out += self.errors(value, self.resolve(schema["$ref"]), path)

        if "type" in schema:
            types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
            for t in types:
                if t not in TYPES:
                    raise SchemaError(f"unknown type {t!r}")
            if not any(TYPES[t](value) for t in types):
                return out + [(where, f"should be {' or '.join(types)}, not {type(value).__name__}: {value!r:.60}")]

        if "const" in schema and not _same(value, schema["const"]):
            out.append((where, f"should be {schema['const']!r}, not {value!r:.60}"))
        if "enum" in schema and not any(_same(value, e) for e in schema["enum"]):
            out.append((where, f"{value!r:.60} is not one of {schema['enum']}"))

        if isinstance(value, str) and "pattern" in schema and not re.search(schema["pattern"], value):
            out.append((where, f"{value!r:.60} does not match {schema['pattern']}"))

        if TYPES["number"](value):
            if "minimum" in schema and value < schema["minimum"]:
                out.append((where, f"{value} is below the minimum {schema['minimum']}"))
            if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
                out.append((where, f"{value} should be above {schema['exclusiveMinimum']}"))
            if "maximum" in schema and value > schema["maximum"]:
                out.append((where, f"{value} is above the maximum {schema['maximum']}"))

        if isinstance(value, dict):
            props = schema.get("properties", {})
            for key in schema.get("required", []):
                if key not in value:
                    out.append((where, f"missing required field {key!r}"))
            for key, item in value.items():
                if "propertyNames" in schema:
                    for _, msg in self.errors(key, schema["propertyNames"], path):
                        out.append((_path(path + [key]), f"name {msg}"))
                if key in props:
                    out += self.errors(item, props[key], path + [key])
                elif "additionalProperties" in schema:
                    extra = schema["additionalProperties"]
                    if extra is False:
                        out.append((_path(path + [key]), f"unknown field (allowed: {', '.join(props)})"))
                    else:
                        out += self.errors(item, extra, path + [key])

        if isinstance(value, list):
            if "minItems" in schema and len(value) < schema["minItems"]:
                out.append((where, f"needs at least {schema['minItems']} item(s), has {len(value)}"))
            if "maxItems" in schema and len(value) > schema["maxItems"]:
                out.append((where, f"allows at most {schema['maxItems']} item(s), has {len(value)}"))
            if "items" in schema:
                for i, item in enumerate(value):
                    out += self.errors(item, schema["items"], path + [i])

        if "anyOf" in schema:
            branches = [self.errors(value, s, path) for s in schema["anyOf"]]
            if all(branches):
                best = min(branches, key=len)
                out.append((where, "matches none of the allowed forms; closest: " + "; ".join(m for _, m in best)))

        return out


def validate(value: Any, schema: dict) -> list[tuple[str, str]]:
    """(path, message) for every way `value` breaks `schema`; empty when valid."""
    return Validator(schema).errors(value)
