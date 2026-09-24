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
import shutil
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

# The arena's user-side alias: the successor runtime-layout base, which is also
# the address the compiler guest creates its arena map at (EBPFOS_ARENA_BASE plus
# one slot stride).  A recorded `arena_user_base` operand is rebased to this,
# while a recorded `arena_base` operand is rebased to wherever the image places
# the code -- the same two rules the runtime's placer applies.
ARENA_USER_BASE = (1 << 44) + (1 << 25)


REQUEST_MAGIC = b"EBPFJIT1"
REQUEST_VERSION = 6
REQUEST_PREFIX = struct.Struct("<8sIIIIQ")
REQUEST_ARENA_PREFIX = struct.Struct("<8sIIIIQ8Q")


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


def relocation_index(program: bytes, instruction: Any) -> int:
    """Validate one recorded relocation index against the verified program.

    A malformed index must never be dropped: a projected site that disappears
    from the totals would turn an unresolved program into a "resolved" report
    and licence an upstream-execution claim.
    """
    if not isinstance(instruction, int) or isinstance(instruction, bool) or \
            instruction < 0 or (instruction + 1) * 8 > len(program):
        fail("call relocation lies outside the packed program")
    return instruction


def classify_instruction(program: bytes, index: int) -> str:
    """Name what the verified program actually contains at one call site."""
    index = relocation_index(program, index)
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
    if not isinstance(layout, Sequence) or isinstance(layout, (str, bytes)):
        fail("component layout is not a sequence")
    for entry in layout:
        if not isinstance(entry, Mapping):
            fail("component layout entry is not a record")
        identity = entry.get("component_identity")
        if not isinstance(identity, str) or not identity:
            fail("component layout entry names no component identity")
        body = entry.get("body_instruction")
        if not isinstance(body, int) or isinstance(body, bool) or body < 0:
            fail("component layout entry has no packable body instruction")
        packed = entry.get("packed_instructions")
        if not isinstance(packed, int) or isinstance(packed, bool) or packed <= 0:
            fail("component layout entry has no packable instruction extent")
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
        if not isinstance(record, Mapping):
            fail("call relocation is not a record")
        instruction = relocation_index(program, record.get("instruction"))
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


def placement_bindings(frozen: Any, image_base: int | None) -> dict[int, int]:
    """The addresses the successor's own placer supplies for recorded operands.

    Two recorded kinds name a place rather than a kernel object.  The arena's
    user-side alias is fixed for every successor image, so it is known even
    before the image exists.  The image's own arena base is wherever the code
    lands, so it can only be supplied by a caller that is placing the code; a
    caller that is not placing anything supplies nothing for it, and a
    recorded operand with no address stays unresolved rather than being bound
    to a place the code will not occupy.
    """
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import upstream_jit_artifact
    resolved: dict[int, int] = {}
    for relocation in frozen.relocations:
        name = upstream_jit_artifact.RELOC_KINDS.get(relocation.kind)
        if name == "arena_user_base":
            resolved[relocation.value] = ARENA_USER_BASE
        elif name == "arena_base" and image_base is not None:
            resolved[relocation.value] = image_base
    return resolved


def bind(manifest: Mapping[str, Any], program: bytes, *,
         manifest_sha256: str, artifact: bytes | None = None,
         request: bytes | None = None, artifact_sha256: str | None = None,
         verifier_source_sha256: str | None = None,
         jit_source_sha256: str | None = None, image_base: int | None = None,
         bindings: Mapping[int, int] | None = None) -> dict[str, Any]:
    report = classify(program, manifest)
    inputs = manifest.get("inputs", {})
    bound: dict[str, Any] = {"present": False}
    if artifact is not None:
        if request is None or artifact_sha256 is None or \
                verifier_source_sha256 is None or jit_source_sha256 is None:
            fail("binding an artifact needs its request and source identities")
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import upstream_jit_artifact
        import upstream_jit_segment
        frozen = upstream_jit_artifact.read_artifact(
            artifact, request, artifact_sha256=artifact_sha256,
            verifier_source_sha256=verifier_source_sha256,
            jit_source_sha256=jit_source_sha256)
        require_request_carries_program(request, program)
        # The claim that upstream verified the code this image runs is only
        # sound if the operands the emitting kernel resolved can be rebound
        # where the code is placed.  Count the projected call sites, then
        # actually relocate the frozen bytes at the placement address, so an
        # operand with no address is a failure and not an assumption.
        # A caller that is not placing the code has not said where it goes, so
        # `apply_relocations` gets the artifact's own address purely to keep
        # its position-independent arithmetic consistent; the bindings decide
        # what actually resolves.
        base = frozen.functions[0].address if image_base is None else image_base
        supplied = dict(bindings) if bindings is not None else \
            placement_bindings(frozen, image_base)
        try:
            segment = upstream_jit_segment.build(
                frozen.functions, frozen.functions[0].address)
            relocated = upstream_jit_segment.apply_relocations(
                bytearray(segment["bytes"]), frozen,
                compiler_origin=segment["compiler_origin"], image_base=base,
                bindings=supplied)
        except (upstream_jit_segment.SegmentError,
                upstream_jit_artifact.ArtifactError) as error:
            fail(str(error))
        bound = {
            "present": True,
            "artifact_sha256": frozen.sha256,
            "request_sha256": frozen.request_sha256,
            "program_id": frozen.program_id,
            "translated_bytes": len(frozen.translated_bpf),
            "native_functions": len(frozen.functions),
            "native_bytes": sum(len(function.code) for function in frozen.functions),
            "placement_image_base": base,
            "translated_relocations_resolved": relocated["resolved"],
            "translated_relocations_unresolved": relocated["unresolved"],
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
        "upstream_execution_claim_allowed":
            report["resolved"] and bound["present"] and
            bound["translated_relocations_resolved"],
    }


def unit_subprogram_entries(manifest: Mapping[str, Any],
                            program: bytes) -> list[int]:
    """Derive subprogram entries from actual local calls, not component layout.

    A component boundary may be a fall-through continuation.  Only an actual
    BPF-to-BPF call target begins a second subprogram; instruction zero remains
    the program entry, including any adapter.
    """
    adapter = manifest.get("entry_adapter_instructions")
    layout = manifest.get("component_layout")
    total = manifest.get("instructions")
    if type(adapter) is not int or adapter < 0 or \
            type(total) is not int or total <= 0 or \
            not isinstance(layout, list) or not layout:
        fail("unit manifest does not describe its own extents")
    if len(program) != total * 8:
        fail("unit program and manifest disagree on their extent")
    ordered = sorted(layout, key=lambda record: record["unit_entry_instruction"])
    cursor = adapter
    layout_entries = set()
    for record in ordered:
        start = record["unit_entry_instruction"]
        packed = record["packed_instructions"]
        if type(start) is not int or type(packed) is not int or packed <= 0:
            fail("unit component layout does not describe its own extent")
        if start != cursor:
            fail("unit components are not contiguous after the entry adapter")
        layout_entries.add(start)
        cursor = start + packed
    if cursor != total:
        fail("unit components do not account for the whole unit")
    entries = {0}
    for index in range(total):
        opcode, registers, _, immediate = INSTRUCTION.unpack_from(
            program, index * 8)
        if opcode != BPF_CALL or registers >> 4 != BPF_PSEUDO_CALL:
            continue
        # An unresolved kfunc relocation uses a self-call sentinel.
        if immediate == -1:
            continue
        target = index + 1 + immediate
        if target not in layout_entries:
            fail("unit local call does not target a component entry")
        entries.add(target)
    return sorted(entries)


def subprogram_extents(program: bytes,
                       subprogram_entries: Sequence[int]) -> dict[int, int]:
    """Give every declared subprogram its end, from the entries themselves.

    A subprogram runs until the next one starts, so the extents come from the
    declared entry set rather than from a separate length the caller could
    state inconsistently with it.
    """
    if len(program) % 8:
        fail("packed program is not instruction aligned")
    total = len(program) // 8
    entries = sorted(set(subprogram_entries))
    if list(entries) != list(subprogram_entries):
        fail("subprogram entries are not sorted and unique")
    if not entries or entries[0] != 0:
        fail("subprogram entries do not start at the program entry")
    if any(not 0 <= entry < total for entry in entries):
        fail("subprogram entry lies outside the packed program")
    bounds = entries[1:] + [total]
    return dict(zip(entries, bounds))


def role_reachable_closure(program: bytes, entry: int,
                           subprogram_entries: Sequence[int]) -> list[int]:
    """Every subprogram the role's entry can actually reach, entry first.

    This is what makes the emitted program independently loadable: a role is
    its entry plus the BPF-to-BPF callees that entry can reach, so the result
    is complete by construction rather than by a boundary drawn around it
    afterwards.  A call to something the unit never declared a subprogram is
    an escaping call and refuses the role outright.
    """
    extents = subprogram_extents(program, subprogram_entries)
    if entry not in extents:
        fail("role entry is not a declared subprogram")
    ordered = [entry]
    pending = [entry]
    seen = {entry}
    while pending:
        start = pending.pop(0)
        for index in range(start, extents[start]):
            opcode, registers, _, immediate = INSTRUCTION.unpack_from(
                program, index * 8)
            if opcode != BPF_CALL or registers >> 4 != BPF_PSEUDO_CALL or \
                    immediate == -1:
                continue
            target = index + 1 + immediate
            if target not in extents:
                fail("role program calls outside the unit's subprograms")
            if target in seen:
                continue
            seen.add(target)
            ordered.append(target)
            pending.append(target)
    return ordered


def emit_role_program(program: bytes, entry: int,
                      subprogram_entries: Sequence[int]) -> dict[str, Any]:
    """Pack a role's entry and its reachable closure as one program.

    The entry is placed first so the emitted program starts where the role
    does, and every displacement is rewritten for the new positions.  A call
    whose target was not copied is refused rather than left pointing at
    whatever now occupies that offset.
    """
    extents = subprogram_extents(program, subprogram_entries)
    closure = role_reachable_closure(program, entry, subprogram_entries)
    placement: dict[int, int] = {}
    emitted = bytearray()
    for start in closure:
        placement[start] = len(emitted) // 8
        emitted.extend(program[start * 8:extents[start] * 8])
    old_to_new: dict[int, int] = {}
    for start in closure:
        for offset in range(extents[start] - start):
            old_to_new[start + offset] = placement[start] + offset
    for old_index, new_index in old_to_new.items():
        opcode, registers, branch, immediate = INSTRUCTION.unpack_from(
            program, old_index * 8)
        if opcode != BPF_CALL or registers >> 4 != BPF_PSEUDO_CALL or \
                immediate == -1:
            continue
        target = old_index + 1 + immediate
        if target not in placement:
            fail("role program closure does not carry a call target")
        displacement = placement[target] - new_index - 1
        if not -0x80000000 <= displacement <= 0x7FFFFFFF:
            fail("role program call displacement overflows")
        INSTRUCTION.pack_into(emitted, new_index * 8, opcode, registers,
                              branch, displacement)
    markers = role_program_placeholders(bytes(emitted))
    if markers:
        fail("role program closure carries a discard marker")
    return {
        "program": bytes(emitted),
        "instructions": len(emitted) // 8,
        "subprogram_entries": sorted(placement.values()),
        "source_subprograms": list(closure),
    }


def emit_role_request(program: bytes,
                      template: bytes | None = None) -> bytes:
    """Wrap an emitted role program in the request ABI that carries it."""
    if not program or len(program) % 8:
        fail("role program is not instruction aligned")
    if template is None:
        header_bytes = REQUEST_PREFIX.size
        request = REQUEST_PREFIX.pack(
            REQUEST_MAGIC, REQUEST_VERSION, header_bytes, len(program) // 8,
            0, header_bytes) + program
    else:
        if len(template) < REQUEST_ARENA_PREFIX.size:
            fail("role request template is shorter than its arena header")
        fields = REQUEST_ARENA_PREFIX.unpack_from(template)
        magic, version, header_bytes, old_instructions, arena_count, offset = \
            fields[:6]
        if (magic != REQUEST_MAGIC or version != REQUEST_VERSION or
                offset != header_bytes or
                header_bytes < REQUEST_ARENA_PREFIX.size or
                len(template) != header_bytes + old_instructions * 8):
            fail("role request template extent is invalid")
        if arena_count > 8 or any(not value for value in fields[6:6 + arena_count]):
            fail("role request template arena set is invalid")
        # A role request can preserve the unit's arena environment without
        # inheriting unrelated relocation coordinates.  Non-zero bytes after
        # the arena prefix mean the template carries kfunc, terminal, bounded
        # memory or BTF metadata which needs its own role-axis remapping.
        if any(template[REQUEST_ARENA_PREFIX.size:header_bytes]):
            fail("role request template carries unsupported relocation metadata")
        header = bytearray(header_bytes)
        REQUEST_ARENA_PREFIX.pack_into(
            header, 0, magic, version, header_bytes, len(program) // 8,
            arena_count, header_bytes, *fields[6:])
        request = bytes(header) + program
    # The reader this request is written for is the one in this module, so
    # prove the round trip here instead of discovering a disagreement in the
    # consumer.
    require_request_carries_program(request, program)
    return request


def emit_role_program_set(contract: Mapping[str, Any], program: bytes,
                          subprogram_entries: Sequence[int],
                          unit_layout: Sequence[Mapping[str, Any]],
                          directory: Any,
                          request_template: bytes | None = None) \
        -> list[dict[str, Any]]:
    """Emit one program and one request per designated role.

    The image says which components are roles; the unit says where each of
    them starts.  Emitting from both means a role's program is the closure of
    the entry the unit authenticated for that identity, so nothing here picks
    a boundary of its own.

    Two roles that emit byte-identical programs are refused.  That is not a
    packing detail: identical bytes mean the two roles are the same program
    under two handles, so publishing both would claim two independently
    verified members where only one exists.
    """
    roles = contract.get("roles")
    edges = contract.get("edges")
    if not isinstance(roles, list) or not roles or \
            not isinstance(edges, list) or not edges:
        fail("role emission needs an authenticated image contract")
    entry_by_identity: dict[str, int] = {}
    for record in unit_layout:
        identity = record.get("component_identity")
        entry = record.get("unit_entry_instruction")
        if not isinstance(identity, str) or type(entry) is not int:
            fail("unit layout does not name a component entry")
        if identity in entry_by_identity:
            fail("unit layout names one component twice")
        entry_by_identity[identity] = entry
    destinations = {edge["destination_component_identity"] for edge in edges}
    directory = pathlib.Path(directory)
    emitted: list[dict[str, Any]] = []
    seen_programs: dict[bytes, str] = {}
    for role in roles:
        identity = role["component_identity"]
        if identity not in destinations:
            fail("designated role is not a continuation destination")
        entry = entry_by_identity.get(identity)
        if entry is None:
            fail("designated role has no entry in this unit")
        built = emit_role_program(program, entry, subprogram_entries)
        body = built["program"]
        duplicate = seen_programs.get(body)
        if duplicate is not None:
            fail("two designated roles emit the same program")
        seen_programs[body] = identity
        request = emit_role_request(body, request_template)
        stem = "role-%016x" % role["role_type"]
        program_path = directory / (stem + ".program.bin")
        request_path = directory / (stem + ".request.bin")
        program_path.write_bytes(body)
        request_path.write_bytes(request)
        emitted.append({
            "component_identity": identity,
            "role_type": role["role_type"],
            "method_id": role["method_id"],
            "contract_digest": role["contract_digest"],
            "entry_instruction": entry,
            "instructions": built["instructions"],
            "source_subprograms": built["source_subprograms"],
            "program": str(program_path),
            "request": str(request_path),
            "program_digest": "sha256:" + hashlib.sha256(body).hexdigest(),
            "request_digest": "sha256:" + hashlib.sha256(request).hexdigest(),
        })
    return emitted


ROLE_MEMBER_REQUIRED = {"artifact", "component_identity", "request"}
# Version 2 carries no relocation table, so nothing can say where its absolute
# operands are and its image cannot be placed.  A role program has to be
# placeable on its own, so the older ABI is refused here rather than at
# placement, where the cause would be a missing table rather than an old
# export.
ROLE_MINIMUM_ARTIFACT_VERSION = 3


def role_program_placeholders(translated: bytes) -> int:
    """Count the discard markers left in the bytes upstream actually verified.

    The generator replaces a call it cannot lower with `bpf_ktime_get_ns`, so
    that helper appearing in a role program means the program upstream
    verified is not the program the component describes.  This reads the
    artifact's own translated BPF, not a record about it.

    Only the call form is decided here.  A `MOV` immediate is a placeholder
    only at a site the generator recorded as a call, and this module is not
    given those sites, so it does not guess at them: `classify` remains the
    consumer that answers that question against a manifest.
    """
    markers = 0
    for index in range(len(translated) // 8):
        opcode, registers, _, immediate = INSTRUCTION.unpack_from(
            translated, index * 8)
        if (opcode == BPF_CALL and registers >> 4 == 0 and
                immediate == BPF_FUNC_KTIME_GET_NS):
            markers += 1
    return markers


def role_program_members(contract: Mapping[str, Any],
                         members: Sequence[Mapping[str, Any]], *,
                         verifier_source_sha256: str,
                         jit_source_sha256: str,
                         emitted: Sequence[Mapping[str, Any]] | None = None,
                         read: Any = None) -> list[dict[str, Any]]:
    """Materialise one independently verified program per designated role.

    The image designates roles and authenticates the crossings into them, but
    a designation is not a program.  This binds a real upstream artifact to
    each one and carries the image's handle and contract digest forward, so
    what the runtime publishes is the artifact that was actually verified for
    that role and not an aggregate the roles were carved out of afterwards.

    Every designated role must be present and every member must be reachable
    as a continuation destination: a role nothing enters cannot be entered
    after publication either, and admitting one would publish an unreachable
    program as though the chain were complete.
    """
    if read is None:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import upstream_jit_artifact
        read = upstream_jit_artifact.read_artifact
    roles = contract.get("roles")
    edges = contract.get("edges")
    if not isinstance(roles, list) or not roles or \
            not isinstance(edges, list) or not edges:
        fail("role program set needs an authenticated image contract")
    # When the requests were emitted here, the artifact a compiler returns
    # has to be for the request that role emitted -- not merely for a
    # well-formed request that happens to hash consistently with itself.
    # Without this the pairing is the caller's word.
    emitted_requests: dict[str, str] = {}
    for record in emitted or ():
        identity = record["component_identity"]
        if identity in emitted_requests:
            fail("emission record names one component twice")
        emitted_requests[identity] = record["request_digest"]
    by_identity = {role["component_identity"]: role for role in roles}
    if len(by_identity) != len(roles):
        fail("image contract designates one component twice")
    destinations = {edge["destination_component_identity"] for edge in edges}
    if not isinstance(members, Sequence) or isinstance(members, (str, bytes)):
        fail("role program members are not a sequence")
    resolved: list[dict[str, Any]] = []
    seen_identities: set[str] = set()
    seen_artifacts: set[str] = set()
    seen_requests: set[str] = set()
    for member in members:
        if not isinstance(member, Mapping) or \
                set(member) != ROLE_MEMBER_REQUIRED:
            fail("role program member is incomplete")
        identity = member["component_identity"]
        role = by_identity.get(identity)
        if role is None:
            fail("role program names a component this image did not designate")
        if identity not in destinations:
            fail("role program is not a continuation destination")
        if identity in seen_identities:
            fail("role program set binds one component twice")
        seen_identities.add(identity)
        artifact_path = pathlib.Path(member["artifact"])
        request_path = pathlib.Path(member["request"])
        if not artifact_path.is_file() or not request_path.is_file():
            fail("role program artifact or request is absent")
        data = artifact_path.read_bytes()
        request = request_path.read_bytes()
        content_digest = "sha256:" + hashlib.sha256(data).hexdigest()
        request_digest = "sha256:" + hashlib.sha256(request).hexdigest()
        # Two roles sharing one artifact or one request would be an aggregate
        # split after the fact, not programs verified independently.
        if content_digest in seen_artifacts:
            fail("role program set reuses one artifact for two roles")
        if request_digest in seen_requests:
            fail("role program set reuses one request for two roles")
        seen_artifacts.add(content_digest)
        seen_requests.add(request_digest)
        expected = emitted_requests.get(identity)
        if expected is not None and expected != request_digest:
            fail("role program artifact is not for the request this role "
                 "emitted")
        frozen = read(
            data, request,
            artifact_sha256=hashlib.sha256(data).hexdigest(),
            verifier_source_sha256=verifier_source_sha256,
            jit_source_sha256=jit_source_sha256)
        if frozen.version < ROLE_MINIMUM_ARTIFACT_VERSION:
            fail("role program artifact predates the relocation table ABI")
        undescribed = [relocation for relocation in frozen.relocations
                       if relocation.kind_name == "undescribed_emission"]
        if undescribed:
            fail("role program carries an operand the emitter could not describe")
        # A role is loaded as its own program, so a call that leaves this
        # export has no callee once the set is split apart.
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import upstream_jit_artifact as _artifact_module
        escaping = _artifact_module.self_contained_violations(frozen)
        if escaping:
            fail("role program is not self-contained: " + escaping[0])
        markers = role_program_placeholders(frozen.translated_bpf)
        if markers:
            fail("role program still contains a discard marker")
        resolved.append({
            "component_identity": identity,
            "role_type": role["role_type"],
            "method_id": role["method_id"],
            "contract_digest": role["contract_digest"],
            "content_digest": content_digest,
            "request_digest": request_digest,
            "artifact": str(artifact_path),
            "request": str(request_path),
            "native_functions": len(frozen.functions),
            "relocations": len(frozen.relocations),
            "artifact_version": frozen.version,
        })
    unbuilt = sorted(set(emitted_requests) - seen_identities)
    if unbuilt:
        fail("a role was emitted but no artifact was bound: " + unbuilt[0])
    absent = sorted(set(by_identity) - seen_identities)
    if absent:
        fail("image designated a role with no program: " + absent[0])
    return resolved


def role_program_request_program(request: bytes) -> bytes:
    """Take the packed program out of the request that carries it.

    The request declares where its payload starts and how long it is, so the
    program does not have to be supplied a second time alongside it.  Passing
    both would allow a caller to classify one program while binding an
    artifact built from another.
    """
    if len(request) < REQUEST_PREFIX.size:
        fail("request is too short to carry a program")
    magic, version, header_bytes, instruction_count, _, program_offset = \
        REQUEST_PREFIX.unpack_from(request)
    if magic != REQUEST_MAGIC or version != REQUEST_VERSION:
        fail("request ABI is not the one this binding reads")
    if program_offset != header_bytes or \
            len(request) != program_offset + instruction_count * 8:
        fail("request extent does not end with the packed program")
    return request[program_offset:]


def role_program_binding(member: Mapping[str, Any],
                         manifest: Mapping[str, Any],
                         image_manifest_sha256: str, *,
                         verifier_source_sha256: str,
                         jit_source_sha256: str,
                         image_base: int | None = None) -> dict[str, Any]:
    """Report one role's own binding against the image it was built for.

    The runtime refuses a report produced from a different successor image, so
    the report has to be per role and has to name that image.  Producing it
    here, from the role's own request manifest and the artifact already
    authenticated for it, is what lets the runtime bind the role without
    re-deriving anything.

    A role whose program still has a projected call site is refused rather
    than reported: the aggregate binding may honestly record projections
    because the aggregate is diagnostic, but a role program is something the
    epoch publishes as executable, and publishing a projection as one would
    claim upstream verified a program it did not.
    """
    artifact = pathlib.Path(member["artifact"]).read_bytes()
    request = pathlib.Path(member["request"]).read_bytes()
    report = bind(
        manifest, role_program_request_program(request),
        manifest_sha256=member["request_digest"].removeprefix("sha256:"),
        artifact=artifact, request=request,
        artifact_sha256=hashlib.sha256(artifact).hexdigest(),
        verifier_source_sha256=verifier_source_sha256,
        jit_source_sha256=jit_source_sha256, image_base=image_base)
    named = report["inputs"]["successor_image_manifest_sha256"]
    if named != image_manifest_sha256:
        fail("role program request was built for a different successor image")
    if not report["resolved"]:
        fail("role program binding still reports a projected call site")
    if not report["artifact"]["present"]:
        fail("role program binding resolved no artifact")
    if report["artifact"]["artifact_sha256"] != \
            member["content_digest"].removeprefix("sha256:"):
        fail("role program binding names a different artifact")
    return report


def role_program_descriptor(members: Sequence[Mapping[str, Any]],
                            manifests: Sequence[Mapping[str, Any]],
                            image_manifest_sha256: str,
                            directory: Any, *,
                            verifier_source_sha256: str,
                            jit_source_sha256: str,
                            image_base: int | None = None) -> list[dict[str, Any]]:
    """Write each role's binding report and describe the set for the runtime.

    The result is exactly what the runtime's entrypoint program set consumes:
    one record per role naming its artifact, its request, its own binding
    report, and the handle and contract digest the image designated.
    """
    if len(members) != len(manifests):
        fail("each role program needs its own request manifest")
    directory = pathlib.Path(directory)
    described: list[dict[str, Any]] = []
    for member, manifest in zip(members, manifests):
        report = role_program_binding(
            member, manifest, image_manifest_sha256,
            verifier_source_sha256=verifier_source_sha256,
            jit_source_sha256=jit_source_sha256, image_base=image_base)
        binding_path = directory / (
            "role-%016x.binding.json" % member["role_type"])
        binding_path.write_bytes(
            json.dumps(report, sort_keys=True, separators=(",", ":")).encode())
        described.append({
            "component_identity": member["component_identity"],
            "role_type": member["role_type"],
            "method_id": member["method_id"],
            "contract_digest": member["contract_digest"],
            "artifact": member["artifact"],
            "request": member["request"],
            "binding": str(binding_path),
        })
    return described


def keyed_path(value: str) -> tuple[str, str]:
    """Split an `identity=path` argument without splitting the path."""
    identity, separator, path = value.partition("=")
    if not separator or not identity or not path:
        fail("expected an identity=path argument")
    return identity, path


def parsed_image_base(value: Any) -> int | None:
    """Read a placement base written as a number or as a hexadecimal string.

    A manifest records the base as text, a caller on the command line may write
    it either way, so both spellings land on the one integer the relocation
    step needs.  An absent base keeps the artifact's own address as the
    placement address.
    """
    if value is None:
        return None
    if isinstance(value, int):
        return value
    text = str(value).strip()
    if not text:
        return None
    try:
        return int(text, 0)
    except ValueError:
        fail("image base is not an integer: " + text)


def emit_role_program_set_atomically(
        contract: Mapping[str, Any], program: bytes,
        subprogram_entries: Sequence[int],
        unit_layout: Sequence[Mapping[str, Any]],
        artifacts: Mapping[str, str],
        request_manifests: Mapping[str, Mapping[str, Any]],
        image_manifest_sha256: str, output: Any, *,
        verifier_source_sha256: str,
        jit_source_sha256: str,
        request_template: bytes | None = None,
        image_base: int | None = None) -> dict[str, Any]:
    """Publish a whole role set, or publish nothing.

    Every file this produces is written into a staging directory that is
    renamed into place only after the last member has been emitted, bound and
    reported.  A member whose artifact is absent, is for another request, or
    still carries a projection therefore leaves no publishable set behind
    rather than a directory that looks like one with a role missing.
    """
    output = pathlib.Path(output)
    if output.exists():
        fail("role program set output already exists")
    stage = output.with_name(output.name + ".staging")
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    try:
        emitted = emit_role_program_set(
            contract, program, subprogram_entries, unit_layout, stage,
            request_template=request_template)
        members = []
        manifests = []
        for record in emitted:
            identity = record["component_identity"]
            artifact = artifacts.get(identity)
            if artifact is None:
                fail("no upstream export was supplied for a designated role")
            manifest = request_manifests.get(identity)
            if manifest is None:
                fail("no request manifest was supplied for a designated role")
            members.append({"component_identity": identity,
                            "artifact": artifact,
                            "request": record["request"]})
            manifests.append(manifest)
        bound = role_program_members(
            contract, members,
            verifier_source_sha256=verifier_source_sha256,
            jit_source_sha256=jit_source_sha256, emitted=emitted)
        described = role_program_descriptor(
            bound, manifests, image_manifest_sha256, stage,
            verifier_source_sha256=verifier_source_sha256,
            jit_source_sha256=jit_source_sha256, image_base=image_base)
        # records carry would be stale the moment the directory is renamed.
        # Rewrite them to where the files will actually be before the
        # manifest is written, so a published set never names a path that
        # only existed while it was being built.
        def published_path(value: str) -> str:
            path = pathlib.Path(value)
            if path.parent != stage:
                return value
            return str(output / path.name)

        for record in emitted:
            for key in ("program", "request"):
                record[key] = published_path(record[key])
        for record in described:
            for key in ("artifact", "request", "binding"):
                record[key] = published_path(record[key])
        set_manifest = {
            "artifact_kind": "ebpfos-entrypoint-program-set",
            "format_version": FORMAT_VERSION,
            "generator_sha256": hashlib.sha256(
                pathlib.Path(__file__).resolve().read_bytes()).hexdigest(),
            "successor_image_manifest_sha256": image_manifest_sha256,
            "image_contract_digest": contract.get("contract_digest"),
            "members": described,
            "emitted": [
                {key: value for key, value in record.items()
                 if key != "program"} for record in emitted],
        }
        (stage / "entrypoint-program-set.json").write_bytes(
            json.dumps(set_manifest, indent=1, sort_keys=True).encode() + b"\n")
        # These are the two files the runtime consumes.  Produce them inside
        # the same staging directory as the authenticated envelope so a crash
        # cannot expose members without their continuation edges (or vice
        # versa).  The descriptor deliberately omits content_digest because
        # the runtime recomputes it; edges need the digest up front, so take it
        # from the already authenticated member set rather than the envelope.
        (stage / "entrypoint-program-members.json").write_bytes(
            json.dumps(described, sort_keys=True,
                       separators=(",", ":")).encode())
        bound_by_identity = {
            member["component_identity"]: member for member in bound
        }
        runtime_edges = []
        for edge in contract["edges"]:
            destination = bound_by_identity.get(
                edge["destination_component_identity"])
            if destination is None:
                fail("continuation edge has no bound destination program")
            runtime_edges.append(dict(
                edge,
                destination_content_digest=destination["content_digest"]))
        (stage / "runtime-continuation-edges.json").write_bytes(
            json.dumps(runtime_edges, sort_keys=True,
                       separators=(",", ":")).encode())
        stage.rename(output)
        return set_manifest
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def main_role_set(args: argparse.Namespace) -> int:
    """Emit, bind and publish one entrypoint program set."""
    for name in ("image_contract", "unit_program", "unit_subprograms",
                 "unit_layout", "image_manifest_sha256", "output_directory",
                 "verifier_source_sha256", "jit_source_sha256"):
        if not getattr(args, name, None):
            fail("emitting a role set needs --" + name.replace("_", "-"))
    contract = json.loads(pathlib.Path(args.image_contract).read_bytes())
    program = pathlib.Path(args.unit_program).read_bytes()
    subprograms = json.loads(pathlib.Path(args.unit_subprograms).read_bytes())
    layout = json.loads(pathlib.Path(args.unit_layout).read_bytes())
    artifacts = dict(keyed_path(value) for value in args.artifact_for)
    manifests = {
        identity: json.loads(pathlib.Path(path).read_bytes())
        for identity, path in (keyed_path(value)
                               for value in args.role_request_manifest)}
    published = emit_role_program_set_atomically(
        contract, program, subprograms, layout, artifacts, manifests,
        args.image_manifest_sha256, args.output_directory,
        verifier_source_sha256=args.verifier_source_sha256,
        jit_source_sha256=args.jit_source_sha256,
        image_base=parsed_image_base(args.image_base))
    print("EBPFOS_UPSTREAM_JIT_ROLE_SET members=%d instructions=%s "
          "image=%s contract=%s output=%s"
          % (len(published["members"]),
             ",".join(str(record["instructions"])
                      for record in published["emitted"]),
             published["successor_image_manifest_sha256"],
             published["image_contract_digest"],
             args.output_directory))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    # `--role-set` emits and binds a whole entrypoint program set; without it
    # the module keeps classifying one aggregate program as before.  Both
    # modes are this one entrypoint so there is no second runner to keep in
    # step with the ABI and the checks above.
    parser.add_argument("--role-set", action="store_true")
    parser.add_argument("--image-contract")
    parser.add_argument("--unit-program")
    parser.add_argument("--unit-subprograms")
    parser.add_argument("--unit-layout")
    parser.add_argument("--image-manifest-sha256")
    parser.add_argument("--image-base")
    parser.add_argument("--artifact-for", action="append", default=[],
                        metavar="IDENTITY=PATH")
    parser.add_argument("--role-request-manifest", action="append",
                        default=[], metavar="IDENTITY=PATH")
    parser.add_argument("--output-directory")
    parser.add_argument("--request-manifest")
    parser.add_argument("--program")
    parser.add_argument("--artifact")
    parser.add_argument("--request")
    parser.add_argument("--artifact-sha256")
    parser.add_argument("--verifier-source-sha256")
    parser.add_argument("--jit-source-sha256")
    parser.add_argument("--output")
    parser.add_argument("--require-resolved", action="store_true")
    args = parser.parse_args(argv)
    if args.role_set:
        return main_role_set(args)
    if not args.request_manifest or not args.program or not args.output:
        fail("classifying one program needs its request manifest, program "
             "and output")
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
