"""Fails if any catalog citation no longer points at a source line that mentions the cited field.

Usage: python tools/verify_citations.py --root <dir containing the service checkouts>
"""
import argparse
import csv
import json
import pathlib
import sys

import yaml

CATALOG = pathlib.Path(__file__).resolve().parent.parent


def source_line(root: pathlib.Path, cite: str) -> str | None:
    path, _, line = cite.rpartition(":")
    file = root / path
    if not file.exists():
        return None
    lines = file.read_text().splitlines()
    n = int(line)
    return lines[n - 1] if 0 < n <= len(lines) else None


def walk_properties(node, found):
    if isinstance(node, dict):
        for name, spec in (node.get("properties") or {}).items():
            if isinstance(spec, dict) and "x-source" in spec:
                found.append((name, spec["x-source"]))
        for value in node.values():
            walk_properties(value, found)
    elif isinstance(node, list):
        for value in node:
            walk_properties(value, found)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(CATALOG.parent))
    root = pathlib.Path(parser.parse_args().root)

    checks = []
    with open(CATALOG / "persistence-inventory.csv") as fh:
        checks += [(f"persistence-inventory.csv: {r['service']}.{r['field']}", r["field"], r["source"]) for r in csv.DictReader(fh)]
    for doc_path in sorted((CATALOG / "contracts").rglob("*")):
        if doc_path.suffix in (".yaml", ".json"):
            doc = yaml.safe_load(doc_path.read_text()) if doc_path.suffix == ".yaml" else json.loads(doc_path.read_text())
            props = []
            walk_properties(doc, props)
            checks += [(f"{doc_path.relative_to(CATALOG)}: {name}", name, cite) for name, cite in props]

    failures = []
    for label, field, cite in checks:
        line = source_line(root, cite)
        if line is None or field not in line:
            failures.append(f"DRIFT {label} -> {cite}: {line!r}")

    print(f"checked {len(checks)} citations, {len(failures)} drifted")
    print("\n".join(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
