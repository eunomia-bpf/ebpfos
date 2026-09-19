#!/usr/bin/env python3
"""Bind the upstream compiler's frozen output to the runtime image that defers to it.

The runtime image records that its authenticated BTF kfunc calls "remain
canonical until the upstream Linux verifier/JIT compiler service", and the
compiler service exports a frozen artifact for a request built from the same
successor image.  Nothing connected the two: the artifact was consumed only by
the export script and by tests, so a runtime image could be built while the
program upstream actually verified had its calls replaced by placeholders.

This module is that consumer.  It answers one question per call site, from the
bytes that were verified rather than from a claim about them: does the packed
program contain a real call there, or a placeholder?  A site rewritten to
`bpf_ktime_get_ns` (or to a `MOV` immediate) is reported as projected, and a
component containing one is not upstream-executable, whatever its records say.

It deliberately does not assert that a projected site is equivalent to the call
it replaced, does not restore any instruction, and does not mark anything ready.
"""

from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import pathlib
import struct
import sys
from typing import Any, Mapping, Sequence

FORMAT_VERSION = 1
INSTRUCTION = struct.Struct("<BBhi")
BPF_CALL = 0x85
BPF_PSEUDO_CALL = 1
BPF_PSEUDO_KFUNC_CALL = 2
BPF_FUNC_KTIME_GET_NS = 5
MOV_IMM = (0xB7, 0xB4)


REQUEST_MAGIC = b"EBPFJIT1"
REQUEST_VERSION = 6
REQUEST_PREFIX = struct.Struct("<8sIIIIQ")


class BindingError(ValueError):
    pass


def fail(message: str) -> None:
    raise BindingError(message)


def require_request_carries_program(request: bytes, program: bytes) -> None:
    """The request must contain exactly these instructions, not merely hash.

    A digest over the whole request says the artifact belongs to *a* request; it
    does not say that request carries the program being classified. A longer,
    unrelated but well-formed request would otherwise be accepted, so the
    payload is compared byte for byte at the offset the request itself declares.
    """
    if len(request) < REQUEST_PREFIX.size:
        fail("request is too short to carry a program")
    magic, version, header_bytes, instruction_count, _, program_offset = \
        REQUEST_PREFIX.unpack_from(request)
    if magic != REQUEST_MAGIC or version != REQUEST_VERSION:
        fail("request ABI is not the one this binding reads")
    if program_offset != header_bytes or header_bytes > len(request):
        fail("request program offset is not its header end")
    if instruction_count * 8 != len(program):
        fail("request instruction count does not match the packed program")
    if len(request) != program_offset + len(program):
        fail("request extent does not end with the packed program")
    if request[program_offset:] != program:
        fail("request does not carry these instructions")


def classify_instruction(program: bytes, index: int) -> str:
    """Name what the verified program actually contains at one call site."""
    if (index + 1) * 8 > len(program):
        fail("call relocation lies outside the packed program")
    opcode, registers, offset, immediate = INSTRUCTION.unpack_from(program, index * 8)
    source = registers >> 4
    if opcode == BPF_CALL and source == BPF_PSEUDO_CALL:
        return "real_pseudo_call"
    if opcode == BPF_CALL and source == BPF_PSEUDO_KFUNC_CALL:
        return "kfunc_call"
    if opcode == BPF_CALL and source == 0:
        if immediate == BPF_FUNC_KTIME_GET_NS:
            return "placeholder_call"
        return "helper_call"
    if opcode in MOV_IMM:
        return "placeholder_mov"
    if offset or immediate:
        return "other"
    return "other"


PROJECTED = ("placeholder_call", "placeholder_mov")


def component_index(layout: Sequence[Mapping[str, Any]]):
    """Map a packed instruction to the component whose body contains it."""
    ordered = sorted(layout, key=lambda value: value["body_instruction"])
    starts = [value["body_instruction"] for value in ordered]

    def owner(instruction: int) -> str | None:
        position = bisect.bisect_right(starts, instruction) - 1
        if position < 0:
            return None
        entry = ordered[position]
        if instruction >= entry["body_instruction"] + entry["packed_instructions"]:
            return None
        return entry["component_identity"]

    return owner


def classify(program: bytes, manifest: Mapping[str, Any]) -> dict[str, Any]:
    root = manifest["root"]
    relocations = root["compiler_call_relocations"]
    owner = component_index(root["component_layout"])
    totals: dict[str, int] = {}
    by_kind: dict[str, dict[str, int]] = {}
    projected_components: dict[str, int] = {}
    called_components: set[str] = set()
    obligations: dict[str, int] = {}
    unrecorded = 0
    for record in relocations:
        instruction = record.get("instruction")
        if not isinstance(instruction, int):
            continue
        kind = record.get("binding_kind", "unknown")
        shape = classify_instruction(program, instruction)
        totals[shape] = totals.get(shape, 0) + 1
        by_kind.setdefault(kind, {})
        by_kind[kind][shape] = by_kind[kind].get(shape, 0) + 1
        component = owner(instruction)
        if component:
            called_components.add(component)
            if shape in PROJECTED:
                projected_components[component] = \
                    projected_components.get(component, 0) + 1
        keys = [key for key in record if key.startswith("publication_requires")]
        for key in keys:
            obligations[key] = obligations.get(key, 0) + 1
        if shape in PROJECTED and not keys:
            unrecorded += 1
    projected = sum(totals.get(shape, 0) for shape in PROJECTED)
    layout = root["component_layout"]
    return {
        "call_sites": {"total": sum(totals.values()), **totals},
        "by_binding_kind": by_kind,
        "projected_call_sites": projected,
        "projected_call_sites_without_obligation": unrecorded,
        "recorded_obligations": obligations,
        "components": {
            "total": len(layout),
            "with_calls": len(called_components),
            "projection_divergent": len(projected_components),
            "upstream_executable": len(called_components) - len(projected_components),
            # The identities are what a publication step can act on: only the
            # first list may be sealed as executing what upstream verified.
            "upstream_executable_identities":
                sorted(called_components - set(projected_components)),
            "projected_call_sites_by_component":
                dict(sorted(projected_components.items())),
        },
        "resolved": projected == 0,
    }


def bind(manifest: Mapping[str, Any], program: bytes, *,
         manifest_sha256: str, artifact: bytes | None = None,
         request: bytes | None = None, artifact_sha256: str | None = None,
         verifier_source_sha256: str | None = None,
         jit_source_sha256: str | None = None) -> dict[str, Any]:
    report = classify(program, manifest)
    inputs = manifest.get("inputs", {})
    bound: dict[str, Any] = {"present": False}
    if artifact is not None:
        if request is None or artifact_sha256 is None or \
                verifier_source_sha256 is None or jit_source_sha256 is None:
            fail("binding an artifact needs its request and source identities")
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import upstream_jit_artifact
        frozen = upstream_jit_artifact.read_artifact(
            artifact, request, artifact_sha256=artifact_sha256,
            verifier_source_sha256=verifier_source_sha256,
            jit_source_sha256=jit_source_sha256)
        require_request_carries_program(request, program)
        bound = {
            "present": True,
            "artifact_sha256": frozen.sha256,
            "request_sha256": frozen.request_sha256,
            "program_id": frozen.program_id,
            "translated_bytes": len(frozen.translated_bpf),
            "native_functions": len(frozen.functions),
            "native_bytes": sum(len(function.code) for function in frozen.functions),
        }
    return {
        "artifact_kind": "ebpfos-upstream-jit-binding",
        "format_version": FORMAT_VERSION,
        "inputs": {
            "generator_sha256": hashlib.sha256(
                pathlib.Path(__file__).resolve().read_bytes()).hexdigest(),
            "request_manifest_sha256": manifest_sha256,
            "program_sha256": hashlib.sha256(program).hexdigest(),
            "successor_image_manifest_sha256":
                inputs.get("successor_image_manifest_sha256"),
            "request_identity": manifest.get("request_identity"),
        },
        "artifact": bound,
        **report,
        "upstream_execution_claim_allowed": report["resolved"] and bound["present"],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request-manifest", required=True)
    parser.add_argument("--program", required=True)
    parser.add_argument("--artifact")
    parser.add_argument("--request")
    parser.add_argument("--artifact-sha256")
    parser.add_argument("--verifier-source-sha256")
    parser.add_argument("--jit-source-sha256")
    parser.add_argument("--output", required=True)
    parser.add_argument("--require-resolved", action="store_true")
    args = parser.parse_args(argv)
    manifest_bytes = pathlib.Path(args.request_manifest).read_bytes()
    manifest = json.loads(manifest_bytes)
    program = pathlib.Path(args.program).read_bytes()
    report = bind(
        manifest, program,
        manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
        artifact=pathlib.Path(args.artifact).read_bytes() if args.artifact else None,
        request=pathlib.Path(args.request).read_bytes() if args.request else None,
        artifact_sha256=args.artifact_sha256,
        verifier_source_sha256=args.verifier_source_sha256,
        jit_source_sha256=args.jit_source_sha256)
    pathlib.Path(args.output).write_bytes(
        json.dumps(report, indent=1, sort_keys=True).encode() + b"\n")
    sites = report["call_sites"]
    print("EBPFOS_UPSTREAM_JIT_BINDING call_sites=%d real=%d kfunc=%d helper=%d "
          "projected=%d without_obligation=%d components_upstream_executable=%d "
          "components_projection_divergent=%d artifact=%s claim_allowed=%s"
          % (sites["total"], sites.get("real_pseudo_call", 0),
             sites.get("kfunc_call", 0), sites.get("helper_call", 0),
             report["projected_call_sites"],
             report["projected_call_sites_without_obligation"],
             report["components"]["upstream_executable"],
             report["components"]["projection_divergent"],
             "BOUND" if report["artifact"]["present"] else "ABSENT",
             report["upstream_execution_claim_allowed"]))
    if args.require_resolved and not report["resolved"]:
        print("EBPFOS_UPSTREAM_JIT_BINDING_UNRESOLVED", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BindingError as error:
        print("EBPFOS_UPSTREAM_JIT_BINDING_FAIL %s" % error, file=sys.stderr)
        raise SystemExit(2)
