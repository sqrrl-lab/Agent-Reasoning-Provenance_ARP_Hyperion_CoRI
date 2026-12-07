"""Validate the published ARP contract and both Hyperion schema collections offline."""

import json
import re
from pathlib import Path
from zipfile import ZipFile

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "hyperion_v0_4_0_FULL_BUNDLE_TEXT.md"
ARCHIVE = ROOT / "Hyperion_RECHECKED_compile-fixed_DERIVED_2026-09-23.zip"
JSON_BLOCK = re.compile(r"^## ((?:schemas|fixtures)/[^\n]+\.json)\n+\x60\x60\x60json\n(.*?)\n\x60\x60\x60", re.MULTILINE | re.DOTALL)


def references(value):
    if isinstance(value, list):
        for item in value:
            yield from references(item)
    elif isinstance(value, dict):
        if "$ref" in value:
            yield value["$ref"]
        for item in value.values():
            yield from references(item)


def registry_for(schemas):
    registry = Registry().with_resources(
        (schema["$id"], Resource.from_contents(schema)) for schema in schemas
    )
    if len(registry) != len(schemas):
        raise ValueError("duplicate schema ID")
    for schema in schemas:
        Draft202012Validator.check_schema(schema)
        resolver = registry.resolver(schema["$id"])
        for ref in references(schema):
            resolver.lookup(ref)
    return registry


def main():
    arp_file = ROOT / "agent-reasoning-provenance-0.1.schema.json"
    schema = json.loads(arp_file.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    if arp_file.read_bytes() != (ROOT / "reference/src/arp/data" / arp_file.name).read_bytes():
        raise ValueError("packaged ARP schema differs from the published contract")

    with ZipFile(ARCHIVE) as source:
        older = [json.loads(source.read(name)) for name in source.namelist()
                 if "/schemas/" in name and name.endswith(".schema.json")]
    registry_for(older)

    blocks = {name: json.loads(body) for name, body in JSON_BLOCK.findall(BUNDLE.read_text(encoding="utf-8"))}
    current = [obj for name, obj in blocks.items() if name.startswith("schemas/")]
    if len(current) != 12 or len(older) != 8:
        raise ValueError("expected all twelve v0.4 and eight archived runtime schemas")
    registry = registry_for(current)
    validator = Draft202012Validator(blocks["schemas/decision-record.schema.json"],
                                     registry=registry, format_checker=FormatChecker())
    fixture = blocks["fixtures/valid-decision-record.example.json"]
    validator.validate(fixture)
    print("ARP schema and package copy agree. All 20 Hyperion schemas and their references resolve.")
    print("The Hyperion v0.4 decision fixture validates using only local resources.")


if __name__ == "__main__":
    main()
