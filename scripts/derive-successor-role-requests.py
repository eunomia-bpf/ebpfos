#!/usr/bin/env python3
"""Materialise one compiler request directory per image-designated role.

`scripts/run-upstream-jit-compiler-kvm.sh` compiles a directory holding an
`upstream-jit-request.bin` and its manifest, so each role needs its own pair
before any per-role artifact can exist.  The request is what the role emitter
produces; the manifest has to describe that emitted program truthfully, which
means its call sites, not the aggregate's.

Nothing here invents a call site.  A role program is a copy of unit
instructions, the unit records which aggregate instruction each of its own
instructions came from, and the aggregate request manifest records which of
those are call relocations.  Composing those three gives each role its real
relocations at their new positions; a role with no call site of its own gets
an empty list because it genuinely has none, not because one was skipped.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/component-gen"))

import upstream_jit_binding as binding  # noqa: E402


def unit_to_aggregate(unit_manifest: dict) -> dict[int, int]:
    """Map each unit instruction to the aggregate instruction it came from."""
    adapter = unit_manifest["entry_adapter_instructions"]
    restoration = unit_manifest["restoration_instruction_map"]
    total = unit_manifest["instructions"]
    if len(restoration) != total - adapter:
        raise SystemExit("unit restoration map does not cover the unit body")
    return {adapter + offset: aggregate
            for offset, aggregate in enumerate(restoration)}


def role_layout(closure, unit_manifest, extents, placement):
    """Name which component owns each copied region of the role program."""
    owner = {record["unit_entry_instruction"]: record["component_identity"]
             for record in unit_manifest["component_layout"]}
    root_identity = unit_manifest["component_identities"][0]
    layout = []
    for start in closure:
        identity = owner.get(start)
        if identity is None and start == 0 and \
                unit_manifest["entry_adapter_instructions"]:
            identity = root_identity
        if identity is None:
            # The entry adapter is not a component; it is still copied, and
            # saying so keeps the layout total rather than leaving a hole a
            # call-site lookup would silently attribute to its neighbour.
            identity = "sha256:" + "00" * 31 + "ad"
        layout.append({"component_identity": identity,
                       "body_instruction": placement[start],
                       "packed_instructions": extents[start] - start})
    return layout


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--unit-directory", required=True)
    parser.add_argument("--image-contract", required=True)
    parser.add_argument("--image-manifest-sha256", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)

    unit = pathlib.Path(args.unit_directory)
    unit_manifest = json.loads(
        (unit / "component-verifier-unit.manifest.json").read_bytes())
    aggregate = json.loads(
        (unit / "upstream-jit-request.manifest.json").read_bytes())
    program = (unit / "component-verifier-unit.bpf.bin").read_bytes()
    contract = json.loads(pathlib.Path(args.image_contract).read_bytes())

    # The unit records the load image its aggregate was built from, and the
    # caller names the image whose contract designates the roles.  If those
    # differ, the component identities in each were minted by a different
    # closure and binding one to the other would produce a role set for an
    # image that never contained it.  Today that surfaces only as "designated
    # role has no entry in this unit", which is true but says nothing about
    # why; where identities happened to overlap it would not surface at all.
    built_from = (aggregate.get("inputs") or {}).get(
        "successor_image_manifest_sha256")
    if built_from and built_from != args.image_manifest_sha256:
        raise SystemExit(
            "unit was built from successor image %s but the contract names "
            "%s; the two closures mint different component identities"
            % (built_from, args.image_manifest_sha256))

    entries = binding.unit_subprogram_entries(unit_manifest, program)
    extents = binding.subprogram_extents(program, entries)
    mapping = unit_to_aggregate(unit_manifest)
    aggregate_root = aggregate.get("aggregate_root", aggregate["root"])
    relocations = {record["instruction"]: record
                   for record in aggregate_root["compiler_call_relocations"]
                   if isinstance(record.get("instruction"), int)}
    provenance = aggregate["inputs"].get("llvm_pointer_provenance_vmlinux_sha256")

    output = pathlib.Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    root_identity = unit_manifest["component_identities"][0]
    layout = [{"component_identity": record["component_identity"],
               "unit_entry_instruction":
                   0 if (record["component_identity"] == root_identity and
                         unit_manifest["entry_adapter_instructions"]) else
                   record["unit_entry_instruction"]}
              for record in unit_manifest["component_layout"]]
    emitted = binding.emit_role_program_set(
        contract, program, entries, layout, output,
        request_template=(unit / "upstream-jit-request.bin").read_bytes())

    described = []
    for record in emitted:
        closure = record["source_subprograms"]
        placement, cursor = {}, 0
        for start in closure:
            placement[start] = cursor
            cursor += extents[start] - start
        role_relocations = []
        for start in closure:
            for offset in range(extents[start] - start):
                unit_index = start + offset
                aggregate_index = mapping.get(unit_index)
                source = relocations.get(aggregate_index)
                if source is None:
                    continue
                role_relocations.append(
                    dict(source, instruction=placement[start] + offset))
        role_dir = output / ("role-%016x" % record["role_type"])
        role_dir.mkdir(parents=True, exist_ok=True)
        request = pathlib.Path(record["request"]).read_bytes()
        (role_dir / "upstream-jit-request.bin").write_bytes(request)
        manifest = {
            "artifact_kind": "ebpfos-upstream-jit-request",
            "format_version": 1,
            "request_identity": record["component_identity"],
            "inputs": {
                "successor_image_manifest_sha256": args.image_manifest_sha256,
                "llvm_pointer_provenance_vmlinux_sha256": provenance,
            },
            "root": {
                "compiler_call_relocations": role_relocations,
                "component_layout": role_layout(
                    closure, unit_manifest, extents, placement),
                "instructions": record["instructions"],
            },
        }
        (role_dir / "upstream-jit-request.manifest.json").write_bytes(
            json.dumps(manifest, indent=1, sort_keys=True).encode() + b"\n")
        described.append({"component_identity": record["component_identity"],
                          "role_type": record["role_type"],
                          "instructions": record["instructions"],
                          "call_relocations": len(role_relocations),
                          "request_directory": str(role_dir)})
    (output / "role-requests.json").write_text(
        json.dumps(described, indent=1, sort_keys=True) + "\n")
    print("EBPFOS_SUCCESSOR_ROLE_REQUESTS roles=%d %s"
          % (len(described),
             " ".join("%016x:%di/%dc" % (record["role_type"],
                                         record["instructions"],
                                         record["call_relocations"])
                      for record in described)))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except binding.BindingError as error:
        print("EBPFOS_SUCCESSOR_ROLE_REQUESTS_FAIL %s" % error, file=sys.stderr)
        raise SystemExit(2)
