#!/usr/bin/env python3
"""Derive the role emitter's unit inputs from an authenticated unit manifest.

`upstream_jit_binding.py --role-set` needs the unit's packed program, its
complete subprogram entry table and its component layout.  The generator
already emits the program and a manifest describing both, but the entry
adapter that precedes the components is not named in the component layout, so
handing that layout in directly omits the unit's first subprogram and shifts
every extent after it.

This derives both tables from the manifest through the same function the
emitter uses, so the build cannot assemble them inconsistently by hand.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/component-gen"))

import upstream_jit_binding as binding  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--unit-directory", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    unit = pathlib.Path(args.unit_directory)
    program = unit / "component-verifier-unit.bpf.bin"
    manifest_path = unit / "component-verifier-unit.manifest.json"
    for required in (program, manifest_path):
        if not required.is_file():
            raise SystemExit("authenticated unit is missing %s" % required.name)
    manifest = json.loads(manifest_path.read_bytes())
    entries = binding.unit_subprogram_entries(manifest)
    body = program.read_bytes()
    if len(body) // 8 != manifest["instructions"]:
        raise SystemExit("unit program and manifest disagree on their extent")
    layout = [{"component_identity": record["component_identity"],
               "unit_entry_instruction": record["unit_entry_instruction"]}
              for record in sorted(
                  manifest["component_layout"],
                  key=lambda record: record["unit_entry_instruction"])]
    output = pathlib.Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    (output / "unit-program.bin").write_bytes(body)
    (output / "unit-subprograms.json").write_text(
        json.dumps(entries, separators=(",", ":")))
    (output / "unit-layout.json").write_text(
        json.dumps(layout, sort_keys=True, separators=(",", ":")))
    print("EBPFOS_SUCCESSOR_ROLE_UNIT instructions=%d adapter=%d "
          "subprograms=%d components=%d"
          % (manifest["instructions"], manifest["entry_adapter_instructions"],
             len(entries), len(layout)))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except binding.BindingError as error:
        print("EBPFOS_SUCCESSOR_ROLE_UNIT_FAIL %s" % error, file=sys.stderr)
        raise SystemExit(2)
