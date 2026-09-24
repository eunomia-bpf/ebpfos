#!/usr/bin/env python3
"""Bind an authenticated role-artifact index into one atomic program set."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
import upstream_jit_binding as binding  # noqa: E402


def sha(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-index", required=True)
    parser.add_argument("--image-contract", required=True)
    parser.add_argument("--unit-directory", required=True)
    parser.add_argument("--image-manifest", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    unit = pathlib.Path(args.unit_directory)
    unit_manifest = json.loads(
        (unit / "component-verifier-unit.manifest.json").read_bytes())
    program = (unit / "component-verifier-unit.bpf.bin").read_bytes()
    subprograms = binding.unit_subprogram_entries(unit_manifest, program)
    root_identity = unit_manifest["component_identities"][0]
    layout = [
        {
            "component_identity": record["component_identity"],
            "unit_entry_instruction": (
                0 if (record["component_identity"] == root_identity and
                      unit_manifest["entry_adapter_instructions"])
                else record["unit_entry_instruction"]),
        }
        for record in unit_manifest["component_layout"]
    ]
    request_template = (unit / "upstream-jit-request.bin").read_bytes()
    # The base the image will place its code at, recorded by the image builder
    # that chose it.  A role's recorded operands can only be rebound where the
    # code actually lands, so binding without it would report a claim the
    # runtime's own placer does not honour.
    image_manifest = pathlib.Path(args.image_manifest).read_bytes()
    described_image = json.loads(image_manifest)
    # The unit's aggregate records which load image minted its component
    # identities.  Binding a unit from one image against another's manifest
    # would place a role set for a closure that image never contained, and
    # the placement base read below would be the wrong image's.
    aggregate_manifest = unit / "upstream-jit-request.manifest.json"
    if aggregate_manifest.is_file():
        built_from = (json.loads(aggregate_manifest.read_bytes()).get(
            "inputs") or {}).get("successor_image_manifest_sha256")
        named = "sha256:" + hashlib.sha256(image_manifest).hexdigest()
        if built_from and built_from != named:
            binding.fail(
                "unit was built from successor image %s but %s was named"
                % (built_from, named))
    image_base = binding.parsed_image_base(
        described_image.get("inputs", {}).get(
            "llvm_pointer_provenance_runtime_base"))
    if image_base is None:
        binding.fail("the successor image manifest names no placement base")
    records = json.loads(pathlib.Path(args.artifact_index).read_bytes())
    artifacts, manifests = {}, {}
    for record in records:
        identity = record["component_identity"]
        artifact = pathlib.Path(record["artifact"])
        request = pathlib.Path(record["request"])
        manifest = pathlib.Path(record["request_manifest"])
        if identity in artifacts or not artifact.is_file() or not request.is_file() or not manifest.is_file():
            binding.fail("role artifact index is duplicate or incomplete")
        if record["artifact_digest"] != "sha256:" + sha(artifact) or \
                record["request_digest"] != "sha256:" + sha(request):
            binding.fail("role artifact index digest does not match its bytes")
        described = json.loads(manifest.read_bytes())
        if described.get("request_identity") != identity:
            binding.fail("role artifact identity does not match its request")
        artifacts[identity] = str(artifact)
        manifests[identity] = described
    published = binding.emit_role_program_set_atomically(
        json.loads(pathlib.Path(args.image_contract).read_bytes()),
        program, subprograms, layout,
        artifacts, manifests,
        "sha256:" + hashlib.sha256(image_manifest).hexdigest(),
        args.output,
        verifier_source_sha256=sha(ROOT / "kernel/kernel/bpf/verifier.c"),
        jit_source_sha256=sha(ROOT / "kernel/arch/x86/net/bpf_jit_comp.c"),
        request_template=request_template, image_base=image_base)
    print("EBPFOS_SUCCESSOR_ROLE_SET_BOUND members=%d output=%s" %
          (len(published["members"]), args.output))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except binding.BindingError as error:
        print("EBPFOS_SUCCESSOR_ROLE_SET_BIND_FAIL %s" % error, file=sys.stderr)
        raise SystemExit(2)
