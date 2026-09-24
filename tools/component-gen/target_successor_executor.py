#!/usr/bin/env python3
"""Generate and semantically close the policy-free successor BPF executor.

The executor is a bootstrap mechanism, not an OS implementation.  Its opcode
surface is generated from the authenticated tinyconfig BPF image.  All memory,
indirect-control and native-portal operations are checked against successor
owned resource/portal tables at run time; policy remains in canonical BPF.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import shutil
import sys
import tempfile
from typing import Any, Mapping, Sequence

import source_component
import target_component_graph
import target_koperation_closure
import target_source_closure
import target_successor_verifier
import whole_image
import whole_image_pages


FORMAT_VERSION = 1
RUNTIME_PAGE_BYTES = 4096
MEMCPY_COMPONENT = "__ebpfos_component_llvm_memcpy_p0_p0_i64"
MEMSET_COMPONENT = "__ebpfos_component_llvm_memset_p0_i64"
RIGHT_READ = 1
RIGHT_WRITE = 2
RIGHT_EXECUTE = 4
PORTAL_ABI_DIRECT = 0
PORTAL_ABI_DYNAMIC_GS_LOAD64 = 1
PORTAL_ABI_UNBOUND_DYNAMIC_IMMEDIATE = 2
PORTAL_ABI_STACK_POINTER_READ = 3
PORTAL_ABI_STACK_POINTER_WRITE = 4
PORTAL_ABI_STACK_CALL = 5
PORTAL_ABI_IRQ_STACK_CALL = 6
PORTAL_ABI_USER_ACCESS_ENABLE = 7
PORTAL_ABI_USER_ACCESS_DISABLE = 8
PORTAL_ABI_USER_COPY_STRING = 9
PORTAL_ABI_STACK_PASSTHROUGH_UNARY_CALL = 10
PORTAL_ABI_DYNAMIC_GS_STORE = 11
PORTAL_ABI_PAGE_CLEAR = 12
PORTAL_ABI_USER_CLEAR = 13

PAGE_CLEAR_CONSTRAINTS = (
    "={cx},={di},={rsp},{ax},0,1,{rsp},~{cc},~{memory},~{dirflag},"
    "~{fpsr},~{flags}")
PAGE_CLEAR_ARGUMENTS = [
    {"llvm_prefix": "i32", "type": "i32", "value": "0",
     "value_kind": "constant"},
    {"llvm_prefix": "i64", "type": "i64", "value": "4096",
     "value_kind": "constant"},
    {"llvm_prefix": "ptr", "type": "ptr", "value": "dynamic",
     "value_kind": "dynamic"},
    {"llvm_prefix": "i64", "type": "i64", "value": "dynamic",
     "value_kind": "dynamic"},
]
PAGE_CLEAR_TEMPLATE = (
    "# ALT: oldinstr\\0A771:\\0A\\09# ALT: oldinstr\\0A771:\\0A\\09call "
    "__clear_pages_unrolled\\0A772:\\0A# ALT: padding\\0A.skip "
    "-(((775f-774f)-(772b-771b)) > 0) * ((775f-774f)-(772b-771b)),0x90"
    "\\0A773:\\0A.pushsection .altinstructions, \\22aM\\22, @progbits, 14"
    "\\0A .long 771b - .\\0A .long 774f - .\\0A .4byte ( 3*32+16)\\0A"
    " .byte 773b-771b\\0A .byte 775f-774f\\0A.popsection\\0A.pushsection "
    ".altinstr_replacement, \\22ax\\22\\0A912: .pushsection "
    ".discard.annotate_data, \\22M\\22, @progbits, 8; .long 912b - ., 1; "
    ".popsection\\0A# ALT: replacement\\0A774:\\0A\\09shrq $$3, %rcx; rep "
    "stosq\\0A775:\\0A.popsection\\0A\\0A772:\\0A# ALT: padding\\0A.skip "
    "-(((775f-774f)-(772b-771b)) > 0) * ((775f-774f)-(772b-771b)),0x90"
    "\\0A773:\\0A.pushsection .altinstructions, \\22aM\\22, @progbits, 14"
    "\\0A .long 771b - .\\0A .long 774f - .\\0A .4byte ( 9*32+ 9)\\0A"
    " .byte 773b-771b\\0A .byte 775f-774f\\0A.popsection\\0A.pushsection "
    ".altinstr_replacement, \\22ax\\22\\0A912: .pushsection "
    ".discard.annotate_data, \\22M\\22, @progbits, 8; .long 912b - ., 1; "
    ".popsection\\0A# ALT: replacement\\0A774:\\0A\\09rep stosb\\0A775:"
    "\\0A.popsection\\0A")

USER_ACCESS_ALT_TEMPLATE = (
    "# ALT: oldinstr\\0A771:\\0A\\09\\0A772:\\0A# ALT: padding\\0A"
    ".skip -(((775f-774f)-(772b-771b)) > 0) * "
    "((775f-774f)-(772b-771b)),0x90\\0A773:\\0A"
    ".pushsection .altinstructions, \\22aM\\22, @progbits, 14\\0A"
    " .long 771b - .\\0A .long 774f - .\\0A"
    " .4byte ( 9*32+20)\\0A .byte 773b-771b\\0A"
    " .byte 775f-774f\\0A.popsection\\0A"
    ".pushsection .altinstr_replacement, \\22ax\\22\\0A"
    "912: .pushsection .discard.annotate_data, \\22M\\22, @progbits, 8; "
    ".long 912b - ., 1; .popsection\\0A# ALT: replacement\\0A"
    "774:\\0A\\09{instruction}\\0A775:\\0A.popsection\\0A")
USER_COPY_STRING_TEMPLATE = (
    "1:\\0A\\09# ALT: oldinstr\\0A771:\\0A\\09rep movsb\\0A772:\\0A"
    "# ALT: padding\\0A.skip -(((775f-774f)-(772b-771b)) > 0) * "
    "((775f-774f)-(772b-771b)),0x90\\0A773:\\0A"
    ".pushsection .altinstructions, \\22aM\\22, @progbits, 14\\0A"
    " .long 771b - .\\0A .long 774f - .\\0A"
    " .4byte (((1 << 0) << 16) $| ((18*32+ 4)))\\0A"
    " .byte 773b-771b\\0A .byte 775f-774f\\0A.popsection\\0A"
    ".pushsection .altinstr_replacement, \\22ax\\22\\0A"
    "912: .pushsection .discard.annotate_data, \\22M\\22, @progbits, 8; "
    ".long 912b - ., 1; .popsection\\0A# ALT: replacement\\0A"
    "774:\\0A\\09call rep_movs_alternative\\0A775:\\0A.popsection\\0A"
    "2:\\0A .pushsection __ex_table, \\22aM\\22, @progbits, 12\\0A"
    " .balign 4\\0A .long (1b) - .\\0A .long (2b) - .\\0A"
    " .long 3 \\0A .popsection\\0A")
USER_CLEAR_TEMPLATE = (
    USER_COPY_STRING_TEMPLATE
    .replace("rep movsb", "rep stosb")
    .replace("((18*32+ 4))", "((12*32+11))")
    .replace("rep_movs_alternative", "rep_stos_alternative"))
USER_CLEAR_CONSTRAINTS = (
    "={cx},={di},={rsp},{ax},0,1,{rsp},~{dirflag},~{fpsr},~{flags}")
USER_COPY_STRING_CONSTRAINTS = (
    "={cx},={di},={si},={rsp},0,1,2,{rsp},~{memory},~{rax},~{dirflag},"
    "~{fpsr},~{flags}")
USER_COPY_STRING_ARGUMENTS = [
    {"llvm_prefix": "i64", "type": "i64", "value": "dynamic",
     "value_kind": "dynamic"},
    {"llvm_prefix": "ptr", "type": "ptr", "value": "dynamic",
     "value_kind": "dynamic"},
    {"llvm_prefix": "ptr", "type": "ptr", "value": "dynamic",
     "value_kind": "dynamic"},
    {"llvm_prefix": "i64", "type": "i64", "value": "dynamic",
     "value_kind": "dynamic"},
]

IRQ_STACK_CALL_TEMPLATE = (
    "movq\\09%rsp, ($3)\\09\\09\\09\\09\\0A"
    "movq\\09$3, %rsp\\09\\09\\09\\09\\0A"
    "call irq_enter_rcu\\09\\09\\09\\09\\0A"
    "movq\\09$4, %rdi\\09\\09\\09\\09\\0A"
    "1: call ${2:c}\\09\\09\\09\\09\\0A"
    ".pushsection .discard.annotate_insn, \\22M\\22, @progbits, 8; "
    ".long 1b - ., 8; .popsection\\09\\09\\09\\0A"
    "call irq_exit_rcu\\09\\09\\09\\09\\0A"
    "popq\\09%rsp\\09\\09\\09\\09\\09\\0A")
IRQ_STACK_CALL_CONSTRAINTS = (
    "={r11},={rsp},i,{r11},r,{r11},{rsp},~{cc},~{rax},~{rcx},~{rdx},"
    "~{rsi},~{rdi},~{r8},~{r9},~{r10},~{memory},~{dirflag},~{fpsr},"
    "~{flags}")
IRQ_STACK_CALL_ARGUMENTS = [
    {"llvm_prefix": "ptr", "type": "ptr", "value": "dynamic",
     "value_kind": "dynamic"},
    {"llvm_prefix": "ptr", "type": "ptr", "value": "dynamic",
     "value_kind": "dynamic"},
    {"llvm_prefix": "ptr", "type": "ptr", "value": "dynamic",
     "value_kind": "dynamic"},
    {"llvm_prefix": "ptr", "type": "ptr", "value": "dynamic",
     "value_kind": "dynamic"},
    {"llvm_prefix": "i64", "type": "i64", "value": "dynamic",
     "value_kind": "dynamic"},
]


class ExecutorError(ValueError):
    pass


def fail(message: str) -> None:
    raise ExecutorError(message)


def stack_passthrough_unary_call(
        descriptor: Mapping[str, Any]) -> tuple[str, int] | None:
    """Recognize Clang's aggregate ABI for an alternatives unary call.

    The second aggregate result and argument are the compiler's logical RSP.
    Invoking that provider directly would install the logical value as the
    executor's hardware stack.  Bind the old-instruction call as the verified
    semantic leaf and carry RSP only as data instead.
    """
    if (descriptor.get("abi") != "direct" or
            descriptor.get("qualifiers") not in {None, ""} or
            descriptor.get("constraints") !=
            "={ax},={rsp},{di},{rsp},~{dirflag},~{fpsr},~{flags}"):
        return None
    match = re.fullmatch(r"sret:\{ (i32|i64), i64 \}\(\1,i64\)",
                         str(descriptor.get("signature")))
    arguments = descriptor.get("arguments")
    if (match is None or not isinstance(arguments, list) or len(arguments) != 2):
        return None
    value_type = match.group(1)
    expected = [
        {"llvm_prefix": value_type, "type": value_type, "value": "dynamic",
         "value_kind": "dynamic"},
        {"llvm_prefix": "i64", "type": "i64", "value": "dynamic",
         "value_kind": "dynamic"},
    ]
    if arguments != expected:
        return None
    template = descriptor.get("template")
    if not isinstance(template, str):
        return None
    call = re.match(
        r"# ALT: oldinstr\\0A771:\\0A\\09call "
        r"([A-Za-z_][A-Za-z0-9_]*)\\0A772:\\0A# ALT: padding\\0A",
        template)
    if call is None or "# ALT: replacement\\0A" not in template:
        return None
    return call.group(1), int(value_type[1:]) // 8


def dynamic_gs_access(
        descriptor: Mapping[str, Any]) -> tuple[str, int] | None:
    """Return the successor per-CPU access kind and width, if exact."""
    if descriptor.get("abi") != "direct":
        return None
    signature = descriptor.get("signature")
    template = descriptor.get("template")
    constraints = descriptor.get("constraints")
    arguments = descriptor.get("arguments")
    widths = {"b": ("i8", 1, "=q", "qi"),
              "w": ("i16", 2, "=r", "ri"),
              "l": ("i32", 4, "=r", "ri"),
              "q": ("i64", 8, "=r", "re")}
    if (signature == "i64(ptr)" and
            template == "movq %gs:${1:a}, $0" and
            constraints == "=r,i,~{dirflag},~{fpsr},~{flags}" and
            arguments == [{
                "llvm_prefix": "ptr", "type": "ptr", "value": "dynamic",
                "value_kind": "dynamic",
            }]):
        return "load", 8
    for suffix, (value_type, width, output, source) in widths.items():
        pointer_prefixes = {f"ptr elementtype({value_type})"}
        if value_type == "i64":
            pointer_prefixes.add("ptr elementtype(ptr)")
        if (signature == f"{value_type}(ptr)" and
                template == f"mov{suffix} %gs:$1, $0" and
                constraints ==
                f"{output},*m,~{{dirflag}},~{{fpsr}},~{{flags}}" and
                isinstance(arguments, list) and len(arguments) == 1 and
                arguments[0].get("llvm_prefix") in pointer_prefixes and
                arguments[0].get("type") == "ptr" and
                arguments[0].get("value") == "dynamic" and
                arguments[0].get("value_kind") == "dynamic"):
            return "load", width
        if (signature == f"void(ptr,{value_type})" and
                template == f"mov{suffix} $1, %gs:$0" and
                constraints ==
                f"=*m,{source},~{{dirflag}},~{{fpsr}},~{{flags}}" and
                isinstance(arguments, list) and len(arguments) == 2 and
                arguments[0].get("llvm_prefix") in pointer_prefixes and
                arguments[0].get("type") == "ptr" and
                arguments[0].get("value") == "dynamic" and
                arguments[0].get("value_kind") == "dynamic" and
                arguments[1] == {
                    "llvm_prefix": value_type, "type": value_type,
                    "value": "dynamic", "value_kind": "dynamic",
                }):
            return "store", width
    return None


def authenticated_input(directory: pathlib.Path, name: str, kind: str) \
        -> tuple[dict[str, Any], str]:
    path = directory / name
    manifest = target_source_closure.load_canonical(path)
    if (manifest.get("artifact_kind") != kind or
            manifest.get("format_version") != FORMAT_VERSION or
            manifest.get("counts", {}).get("unknown") != 0 or
            manifest.get("counts", {}).get("native_fallback") != 0):
        fail(f"authenticated input is incomplete: {name}")
    return manifest, source_component.sha256_file(path)


def portal_records(directory: pathlib.Path,
                   manifest: Mapping[str, Any]) -> list[dict[str, Any]]:
    path = directory / "portal-table.ndjson"
    artifact = manifest.get("artifacts", {}).get(path.name)
    if (not isinstance(artifact, dict) or artifact.get("file") != path.name or
            artifact.get("sha256") != source_component.sha256_file(path) or
            artifact.get("bytes") != path.stat().st_size):
        fail("executor portal table identity differs")
    return target_component_graph.load_records(path, artifact.get("records"))


def bpf_portal_stack_extents(
        directory: pathlib.Path, manifest: Mapping[str, Any],
        records: Sequence[Mapping[str, Any]],
        layout: Sequence[Mapping[str, Any]]) \
        -> tuple[dict[int, int], int, list[int]]:
    """Bind generated BPF portal entries into the exact-entry stack profile."""
    path = directory / "bpf-portals.bin"
    artifact = manifest.get("artifacts", {}).get(path.name)
    if (not isinstance(artifact, Mapping) or
            artifact.get("file") != path.name or
            artifact.get("sha256") != source_component.sha256_file(path) or
            artifact.get("bytes") != path.stat().st_size):
        fail("executor BPF portal identity differs")
    raw = path.read_bytes()
    if not raw or len(raw) & 15 or not layout:
        fail("executor BPF portal image is malformed")
    base_end = max(
        value.get("virtual_offset", -1) + value.get("bytes", -1)
        for value in layout)
    if base_end < 0:
        fail("executor BPF portal runtime base is malformed")
    runtime_base = ((base_end + RUNTIME_PAGE_BYTES - 1) &
                    -RUNTIME_PAGE_BYTES)
    extents: dict[int, int] = {}
    encoded_offsets: set[int] = set()
    indices: list[int | None] = [None] * (len(raw) // 16)
    for portal in records:
        if portal.get("direction") != "bpf-to-native":
            continue
        index = portal.get("index")
        offset = portal.get("portal_offset")
        if (not isinstance(index, int) or index < 0 or index >= 1 << 31 or
                portal.get("portal_arena") != "successor-bpf-portal-rx" or
                portal.get("bytes") != 16 or not isinstance(offset, int) or
                offset < 0 or offset & 15 or offset > len(raw) - 16 or
                offset in encoded_offsets):
            fail("executor BPF portal entry is malformed")
        expected = (b"\x85\xf0\0\0" + index.to_bytes(4, "little") +
                    b"\x95\0\0\0\0\0\0\0")
        if raw[offset:offset + 16] != expected:
            fail("executor BPF portal encoding differs from its table")
        encoded_offsets.add(offset)
        extents[runtime_base + offset] = 0
        indices[offset // 16] = index
    if encoded_offsets != set(range(0, len(raw), 16)):
        fail("executor BPF portal image is not completely described")
    if any(value is None for value in indices):
        fail("executor BPF portal index table is incomplete")
    return extents, runtime_base, [
        value for value in indices if value is not None]


def portal_abi(portal: Mapping[str, Any]) -> int:
    descriptor = portal.get("semantic_descriptor")
    if portal.get("direction") != "bpf-to-native" or descriptor is None:
        return PORTAL_ABI_DIRECT
    if not isinstance(descriptor, Mapping):
        fail("portal semantic descriptor is malformed")
    if (descriptor.get("abi") == "direct" and
            descriptor.get("operation") == "read" and
            descriptor.get("register") == "rsp" and
            descriptor.get("value_type") == "i64" and
            descriptor.get("arguments") is None and
            descriptor.get("constraints") is None and
            descriptor.get("template") is None):
        return PORTAL_ABI_STACK_POINTER_READ
    if (descriptor.get("abi") == "direct" and
            descriptor.get("operation") == "write" and
            descriptor.get("register") == "rsp" and
            descriptor.get("value_type") == "i64" and
            descriptor.get("arguments") is None and
            descriptor.get("constraints") is None and
            descriptor.get("template") is None):
        return PORTAL_ABI_STACK_POINTER_WRITE
    arguments = descriptor.get("arguments")
    constraints = descriptor.get("constraints")
    if (arguments is None and constraints is None and
            descriptor.get("template") is None):
        return PORTAL_ABI_DIRECT
    if (not isinstance(arguments, list) or
            not all(isinstance(argument, dict) for argument in arguments) or
            not isinstance(constraints, str)):
        fail("portal semantic descriptor is malformed")
    consuming = target_koperation_closure.inline_consuming_constraints(
        constraints)
    if len(consuming) != len(arguments):
        fail("portal semantic descriptor constraint arity differs")
    if stack_passthrough_unary_call(descriptor) is not None:
        return PORTAL_ABI_STACK_PASSTHROUGH_UNARY_CALL
    gs_access = dynamic_gs_access(descriptor)
    if gs_access is not None:
        return (PORTAL_ABI_DYNAMIC_GS_LOAD64 if gs_access[0] == "load" else
                PORTAL_ABI_DYNAMIC_GS_STORE)
    if (descriptor.get("abi") == "direct" and
            descriptor.get("signature") ==
            "sret:{ i64, ptr, ptr, i64 }(i64,ptr,ptr,i64)" and
            descriptor.get("template") == USER_COPY_STRING_TEMPLATE and
            constraints == USER_COPY_STRING_CONSTRAINTS and
            arguments == USER_COPY_STRING_ARGUMENTS):
        return PORTAL_ABI_USER_COPY_STRING
    if (descriptor.get("abi") == "direct" and
            descriptor.get("qualifiers") == "sideeffect" and
            descriptor.get("signature") ==
            "sret:{ i64, ptr, i64 }(i32,i64,ptr,i64)" and
            descriptor.get("template") == USER_CLEAR_TEMPLATE and
            constraints == USER_CLEAR_CONSTRAINTS and
            len(arguments) == 4 and arguments[0] == {
                "llvm_prefix": "i32", "type": "i32", "value": "0",
                "value_kind": "constant",
            } and arguments[2:] == [
                {"llvm_prefix": "ptr", "type": "ptr", "value": "dynamic",
                 "value_kind": "dynamic"},
                {"llvm_prefix": "i64", "type": "i64", "value": "dynamic",
                 "value_kind": "dynamic"},
            ] and arguments[1].get("llvm_prefix") == "i64" and
            arguments[1].get("type") == "i64" and
            ((arguments[1].get("value_kind") == "dynamic" and
              arguments[1].get("value") == "dynamic") or
             (arguments[1].get("value_kind") == "constant" and
              isinstance(arguments[1].get("value"), str) and
              arguments[1]["value"].isdigit() and
              0 < int(arguments[1]["value"]) <= 4096))):
        return PORTAL_ABI_USER_CLEAR
    if (descriptor.get("abi") == "direct" and
            descriptor.get("signature") == "void()" and
            constraints == "~{memory},~{dirflag},~{fpsr},~{flags}" and
            arguments == []):
        if descriptor.get("template") == \
                USER_ACCESS_ALT_TEMPLATE.format(instruction="stac"):
            return PORTAL_ABI_USER_ACCESS_ENABLE
        if descriptor.get("template") == \
                USER_ACCESS_ALT_TEMPLATE.format(instruction="clac"):
            return PORTAL_ABI_USER_ACCESS_DISABLE
    if (descriptor.get("abi") == "typed-frame" and
            descriptor.get("signature") ==
            "sret:{ ptr, i64 }(ptr,ptr,ptr,ptr,i64)" and
            descriptor.get("template") == IRQ_STACK_CALL_TEMPLATE and
            constraints == IRQ_STACK_CALL_CONSTRAINTS and
            arguments == IRQ_STACK_CALL_ARGUMENTS):
        return PORTAL_ABI_IRQ_STACK_CALL
    if (descriptor.get("abi") == "direct" and
            descriptor.get("qualifiers") == "sideeffect" and
            descriptor.get("signature") ==
            "sret:{ i64, ptr, i64 }(i32,i64,ptr,i64)" and
            descriptor.get("template") == PAGE_CLEAR_TEMPLATE and
            constraints == PAGE_CLEAR_CONSTRAINTS and
            arguments == PAGE_CLEAR_ARGUMENTS):
        return PORTAL_ABI_PAGE_CLEAR
    branch_destinations = descriptor.get("branch_destinations")
    if (descriptor.get("abi") == "direct" and
            isinstance(descriptor.get("signature"), str) and
            descriptor["signature"].startswith("branch:") and
            isinstance(branch_destinations, int) and
            branch_destinations >= 2 and
            descriptor["signature"].endswith(f"/{branch_destinations}")):
        # asm-goto destinations are relocation-bound into the generated,
        # verifier-proven KOperation leaf.  The leaf returns the selected
        # destination ordinal to canonical BPF; its label operand is not an
        # unbound run-time immediate supplied by the caller.
        return PORTAL_ABI_DIRECT
    if (descriptor.get("abi") == "direct" and
            descriptor.get("signature") == "i64(i64)" and
            descriptor.get("template") == "call preempt_schedule_thunk" and
            constraints == "={rsp},{rsp},~{dirflag},~{fpsr},~{flags}" and
            arguments == [{
                "llvm_prefix": "i64", "type": "i64", "value": "dynamic",
                "value_kind": "dynamic",
            }]):
        return PORTAL_ABI_STACK_CALL
    dynamic_immediate = any(
        argument.get("value_kind") == "dynamic" and constraint == "i"
        for argument, constraint in zip(arguments, consuming))
    if not dynamic_immediate:
        return PORTAL_ABI_DIRECT
    return PORTAL_ABI_UNBOUND_DYNAMIC_IMMEDIATE


def observed_opcodes(profile: Mapping[str, Any]) -> set[int]:
    values = profile.get("opcodes")
    if not isinstance(values, dict) or not values:
        fail("verifier opcode profile is absent")
    result: set[int] = set()
    for key, count in values.items():
        if (not isinstance(key, str) or not key.startswith("0x") or
                not isinstance(count, int) or count <= 0):
            fail("verifier opcode profile is malformed")
        try:
            opcode = int(key, 16)
        except ValueError:
            fail("verifier opcode profile contains a malformed opcode")
        if not 0 <= opcode <= 255 or opcode in result:
            fail("verifier opcode profile contains a duplicate opcode")
        result.add(opcode)
    return result


def successor_stack_extent_table(
        code: bytes, symbols: Sequence[Mapping[str, Any]], stack_bytes: int,
        layout: Sequence[Mapping[str, Any]] | None = None,
        additional_runtime_extents: Mapping[int, int] | None = None) \
        -> tuple[list[tuple[int, int] | None], int, dict[int, int]]:
    """Build a fail-closed exact-function stack-clear profile.

    Direct R10 memory operands expose their exact verifier-reachable tail.
    Any other use of R10 can create or escape a derived stack pointer, so that
    function conservatively retains whole-frame clearing.
    """
    functions: dict[int, tuple[int, str]] = {}
    for symbol in symbols:
        if (symbol.get("arena") != "successor-code" or
                symbol.get("symbol_type") != whole_image.STT_FUNC or
                not isinstance(symbol.get("arena_offset"), int) or
                not isinstance(symbol.get("bytes"), int) or
                symbol["bytes"] <= 0):
            continue
        offset, size = symbol["arena_offset"], symbol["bytes"]
        name = symbol.get("name")
        if (not isinstance(name, str) or not name or offset < 0 or
                (offset | size) & 7 or offset + size > len(code)):
            fail("successor BPF function stack extent is malformed")
        previous = functions.get(offset)
        if previous is not None and previous[0] != size:
            fail("aliased successor BPF functions disagree on their extent")
        functions[offset] = (size, name)
    if not functions:
        fail("successor BPF function stack extent profile is empty")

    widths = {0x00: 4, 0x08: 2, 0x10: 1, 0x18: 8}
    extents: dict[int, int] = {}
    for offset, (size, _) in sorted(functions.items()):
        extent = 0
        derived = False
        for place in range(offset, offset + size, 8):
            opcode = code[place]
            if opcode == 0:
                continue
            registers = code[place + 1]
            dst, src = registers & 15, registers >> 4
            instruction_class = opcode & 7
            direct = False
            if instruction_class == 1 and src == 10:
                direct = True
            elif instruction_class in (2, 3) and dst == 10:
                direct = True
            if direct:
                width = widths[opcode & 0x18]
                displacement = int.from_bytes(
                    code[place + 2:place + 4], "little", signed=True)
                if (displacement >= 0 or displacement + width > 0 or
                        -displacement > stack_bytes):
                    fail("successor BPF direct stack access escapes its frame")
                extent = max(extent, -displacement)
                if instruction_class == 3 and src == 10:
                    derived = True
            elif src == 10 or dst == 10:
                derived = True
        extents[offset] = stack_bytes if derived else (extent + 7) & ~7

    runtime_extents = dict(extents)
    if layout is not None:
        runtime_extents = {}
        code_layout = [value for value in layout
                       if value.get("source_arena") == "successor-code"]
        for offset, extent in extents.items():
            size = functions[offset][0]
            matches = [
                value for value in code_layout
                if value.get("source_arena_offset", -1) <= offset and
                offset + size <= value.get("source_arena_offset", -1) +
                value.get("bytes", -1)]
            if len(matches) != 1:
                fail("successor BPF function lacks one runtime layout extent")
            value = matches[0]
            runtime_offset = (value["virtual_offset"] + offset -
                              value["source_arena_offset"])
            if runtime_offset in runtime_extents:
                fail("successor BPF runtime function offset is duplicated")
            runtime_extents[runtime_offset] = extent

    for offset, extent in sorted((additional_runtime_extents or {}).items()):
        if (not isinstance(offset, int) or offset < 0 or
                offset >= 0xffffffff or offset & 7 or
                not isinstance(extent, int) or extent < 0 or
                extent > stack_bytes or extent & 7):
            fail("additional successor BPF stack extent is malformed")
        previous = runtime_extents.get(offset)
        if previous is not None and previous != extent:
            fail("successor BPF runtime stack extents disagree")
        runtime_extents[offset] = extent

    table_size = 1
    while table_size < len(runtime_extents) * 2:
        table_size <<= 1
    slots: list[tuple[int, int] | None] = [None] * table_size
    max_probe = 0
    for offset, extent in sorted(runtime_extents.items()):
        index = ((offset >> 3) * 2654435761) & (table_size - 1)
        probe = 0
        while slots[index] is not None:
            probe += 1
            if probe >= table_size:
                fail("successor BPF stack extent hash table is full")
            index = (index + 1) & (table_size - 1)
        slots[index] = (offset + 1, extent)
        max_probe = max(max_probe, probe)
    return slots, max_probe, extents


def interpreter_source(opcodes: set[int], stack_bytes: int,
                       max_call_depth: int, max_steps: int,
                       interrupt_enable_portal: int,
                       interrupt_enable_identity_low: int,
                       memset_accelerator_identity_low: int = 0,
                       memcpy_accelerator_identity_low: int = 0,
                       opcode_counts: Mapping[int, int] | None = None,
                       stack_extent_slots: Sequence[
                           tuple[int, int] | None] | None = None,
                       stack_extent_max_probe: int = 0,
                       portal_trampoline_runtime_offset: int = 0,
                       portal_trampoline_indices: Sequence[int] = (),
                       lapic_events_template_address: int = 0,
                       lapic_timer_shutdown_entry: int = 0) -> str:
    if stack_bytes < 512 or stack_bytes & 7:
        fail("successor executor stack frame size is invalid")
    if not 1 <= max_call_depth <= 64 or max_steps < 1:
        fail("successor executor bounds are invalid")
    authority_tag = int(
        target_successor_verifier.RUNTIME_AUTHORITY_PROFILE.removeprefix(
            "sha256:")[:16], 16)
    slots = list(stack_extent_slots or [None])
    if (len(slots) & (len(slots) - 1) or
            stack_extent_max_probe < 0 or
            stack_extent_max_probe >= len(slots)):
        fail("successor stack extent lookup profile is invalid")
    trampoline_indices = list(portal_trampoline_indices)
    if (portal_trampoline_runtime_offset < 0 or
            portal_trampoline_runtime_offset & 15 or
            any(not isinstance(value, int) or value < 0 or value >= 1 << 31
                for value in trampoline_indices)):
        fail("successor portal trampoline profile is invalid")
    if lapic_events_template_address < 0 or lapic_timer_shutdown_entry < 0:
        fail("successor LAPIC timer quiesce profile is invalid")
    extent_entries = sum(value is not None for value in slots)
    extent_initializers = "\n".join(
        f"    [{index}] = {{ {value[0]}U, {value[1]}U, 0 }},"
        for index, value in enumerate(slots) if value is not None)
    if not extent_initializers:
        extent_initializers = "    { 0, 0, 0 },"
    trampoline_initializers = ",".join(
        str(value) for value in trampoline_indices) or "0"

    cases = {
        0x05: "pc = branch(pc, off);",
        0x07: "r[dst] += (u64)(s64)imm; pc += 8;",
        0x0F: "r[dst] += r[src]; pc += 8;",
        0x15: "pc = r[dst] == (u64)(s64)imm ? branch(pc, off) : pc + 8;",
        0x18: "if (fetch_virtual_end - fetch_virtual_start >= 16 && pc <= fetch_virtual_end - 16) { put64(next, get64(fetch_host_start + (pc + 8 - fetch_virtual_start))); } else if (fetch(ctx, pc + 8, next)) { ctx->fault_address = pc + 8; ctx->fault_bytes = 8; FAIL(BAD_EXEC); } value = (u32)imm | ((u64)get32(next + 4) << 32); if (src == PERCPU_LDDW_SRC) { if (percpu_lddw(ctx, value, &value)) FAIL(BAD_MEMORY); } else if (src != 0) FAIL(BAD_OPCODE); r[dst] = value; pc += 16;",
        0x1D: "pc = r[dst] == r[src] ? branch(pc, off) : pc + 8;",
        0x1F: "r[dst] -= r[src]; pc += 8;",
        0x25: "pc = r[dst] > (u64)(s64)imm ? branch(pc, off) : pc + 8;",
        0x27: "r[dst] *= (u64)(s64)imm; pc += 8;",
        0x2D: "pc = r[dst] > r[src] ? branch(pc, off) : pc + 8;",
        0x2F: "r[dst] *= r[src]; pc += 8;",
        0x37: "value = (u64)(s64)imm; if (!value) return BAD_DIVIDE; r[dst] /= value; pc += 8;",
        0x3D: "pc = r[dst] >= r[src] ? branch(pc, off) : pc + 8;",
        0x3F: "if (!r[src]) return BAD_DIVIDE; r[dst] /= r[src]; pc += 8;",
        0x47: "r[dst] |= (u64)(s64)imm; pc += 8;",
        0x4F: "r[dst] |= r[src]; pc += 8;",
        0x55: "pc = r[dst] != (u64)(s64)imm ? branch(pc, off) : pc + 8;",
        0x57: "r[dst] &= (u64)(s64)imm; pc += 8;",
        0x5D: "pc = r[dst] != r[src] ? branch(pc, off) : pc + 8;",
        0x5F: "r[dst] &= r[src]; pc += 8;",
        0x61: "if (bpf_load(ctx, r[src], off, &value, 4)) return BAD_MEMORY; r[dst] = (u32)value; pc += 8;",
        0x63: "value = (u32)r[src]; if (bpf_store(ctx, r[dst], off, value, 4)) return BAD_MEMORY; pc += 8;",
        0x65: "pc = (s64)r[dst] > (s64)imm ? branch(pc, off) : pc + 8;",
        0x67: "r[dst] <<= (u32)imm & 63; pc += 8;",
        0x69: "if (bpf_load(ctx, r[src], off, &value, 2)) return BAD_MEMORY; r[dst] = (u16)value; pc += 8;",
        0x6B: "value = (u16)r[src]; if (bpf_store(ctx, r[dst], off, value, 2)) return BAD_MEMORY; pc += 8;",
        0x6D: "pc = (s64)r[dst] > (s64)r[src] ? branch(pc, off) : pc + 8;",
        0x6F: "r[dst] <<= r[src] & 63; pc += 8;",
        0x71: "if (bpf_load(ctx, r[src], off, &value, 1)) return BAD_MEMORY; r[dst] = (u8)value; pc += 8;",
        0x73: "value = (u8)r[src]; if (bpf_store(ctx, r[dst], off, value, 1)) return BAD_MEMORY; pc += 8;",
        0x77: "r[dst] >>= (u32)imm & 63; pc += 8;",
        0x79: "if (bpf_load(ctx, r[src], off, &value, 8)) return BAD_MEMORY; r[dst] = value; pc += 8;",
        0x7B: "if (bpf_store(ctx, r[dst], off, r[src], 8)) return BAD_MEMORY; pc += 8;",
        0x7D: "pc = (s64)r[dst] >= (s64)r[src] ? branch(pc, off) : pc + 8;",
        0x7F: "r[dst] >>= r[src] & 63; pc += 8;",
        0x85: "ctx->fuel = fuel; status = call_instruction(ctx, r, &pc, src, imm); fuel = ctx->fuel; if (status) goto done;",
        0x87: "r[dst] = (u64)-(s64)r[dst]; pc += 8;",
        0x8D: "if (imm < 0 || imm > 9) FAIL(BAD_CALL); status = enter(ctx, r, &pc, r[(u32)imm]); if (status) goto done;",
        0x95: "status = leave(ctx, r, &pc, base_depth); if (status == FINISHED) { out->value = r[0]; status = OK; goto done; } if (status) goto done;",
        0x97: "value = (u64)(s64)imm; if (!value) return BAD_DIVIDE; r[dst] %= value; pc += 8;",
        0x9F: "if (!r[src]) return BAD_DIVIDE; r[dst] %= r[src]; pc += 8;",
        0xA7: "r[dst] ^= (u64)(s64)imm; pc += 8;",
        0xAF: "r[dst] ^= r[src]; pc += 8;",
        0xB7: "r[dst] = (u64)(s64)imm; pc += 8;",
        0xBF: "r[dst] = r[src]; pc += 8;",
        0xC7: "r[dst] = (u64)((s64)r[dst] >> ((u32)imm & 63)); pc += 8;",
        0xCF: "r[dst] = (u64)((s64)r[dst] >> (r[src] & 63)); pc += 8;",
        0xDC: "if (imm == 16) r[dst] = swap16((u16)r[dst]); else if (imm == 32) r[dst] = swap32((u32)r[dst]); else if (imm == 64) r[dst] = swap64(r[dst]); else return BAD_OPCODE; pc += 8;",
        0x04: "r[dst] = (u32)(r[dst] + (u32)imm); pc += 8;",
        0x0C: "r[dst] = (u32)(r[dst] + r[src]); pc += 8;",
        0x1C: "r[dst] = (u32)(r[dst] - r[src]); pc += 8;",
        0x24: "r[dst] = (u32)(r[dst] * (u32)imm); pc += 8;",
        0x2C: "r[dst] = (u32)(r[dst] * r[src]); pc += 8;",
        0x34: "value = (u32)imm; if (!value) return BAD_DIVIDE; r[dst] = (u32)((u32)r[dst] / value); pc += 8;",
        0x3C: "if (!r[src]) return BAD_DIVIDE; r[dst] = (u32)((u32)r[dst] / (u32)r[src]); pc += 8;",
        0x44: "r[dst] = (u32)(r[dst] | (u32)imm); pc += 8;",
        0x4C: "r[dst] = (u32)(r[dst] | r[src]); pc += 8;",
        0x54: "r[dst] = (u32)(r[dst] & (u32)imm); pc += 8;",
        0x5C: "r[dst] = (u32)(r[dst] & r[src]); pc += 8;",
        0x64: "r[dst] = (u32)(r[dst] << ((u32)imm & 31)); pc += 8;",
        0x6C: "r[dst] = (u32)(r[dst] << (r[src] & 31)); pc += 8;",
        0x74: "r[dst] = (u32)(r[dst] >> ((u32)imm & 31)); pc += 8;",
        0x7C: "r[dst] = (u32)(r[dst] >> (r[src] & 31)); pc += 8;",
        0x84: "r[dst] = (u32)(0u - (u32)r[dst]); pc += 8;",
        0x94: "value = (u32)imm; if (!value) return BAD_DIVIDE; r[dst] = (u32)((u32)r[dst] % value); pc += 8;",
        0x9C: "if (!r[src]) return BAD_DIVIDE; r[dst] = (u32)((u32)r[dst] % (u32)r[src]); pc += 8;",
        0xA4: "r[dst] = (u32)(r[dst] ^ (u32)imm); pc += 8;",
        0xAC: "r[dst] = (u32)(r[dst] ^ r[src]); pc += 8;",
        0xB4: "r[dst] = (u32)imm; pc += 8;",
        0xBC: "r[dst] = (u32)r[src]; pc += 8;",
        0xC4: "r[dst] = (u32)(((s64)(s32)(u32)r[dst]) >> ((u32)imm & 31)); pc += 8;",
        0xCC: "r[dst] = (u32)(((s64)(s32)(u32)r[dst]) >> (r[src] & 31)); pc += 8;",
        0xA5: "pc = r[dst] < (u64)(s64)imm ? branch(pc, off) : pc + 8;",
        0xAD: "pc = r[dst] < r[src] ? branch(pc, off) : pc + 8;",
        0xBD: "pc = r[dst] <= r[src] ? branch(pc, off) : pc + 8;",
        0xC5: "pc = (s64)r[dst] < (s64)imm ? branch(pc, off) : pc + 8;",
        0xCD: "pc = (s64)r[dst] < (s64)r[src] ? branch(pc, off) : pc + 8;",
        0xDD: "pc = (s64)r[dst] <= (s64)r[src] ? branch(pc, off) : pc + 8;",
        0x16: "pc = ((u32)r[dst] == (u32)imm) ? branch(pc, off) : pc + 8;",
        0x1E: "pc = ((u32)r[dst] == (u32)r[src]) ? branch(pc, off) : pc + 8;",
        0x26: "pc = ((u32)r[dst] > (u32)imm) ? branch(pc, off) : pc + 8;",
        0x2E: "pc = ((u32)r[dst] > (u32)r[src]) ? branch(pc, off) : pc + 8;",
        0x3E: "pc = ((u32)r[dst] >= (u32)r[src]) ? branch(pc, off) : pc + 8;",
        0x56: "pc = ((u32)r[dst] != (u32)imm) ? branch(pc, off) : pc + 8;",
        0x5E: "pc = ((u32)r[dst] != (u32)r[src]) ? branch(pc, off) : pc + 8;",
        0x66: "pc = ((s32)(u32)r[dst] > (s32)(u32)imm) ? branch(pc, off) : pc + 8;",
        0x6E: "pc = ((s32)(u32)r[dst] > (s32)(u32)r[src]) ? branch(pc, off) : pc + 8;",
        0x7E: "pc = ((s32)(u32)r[dst] >= (s32)(u32)r[src]) ? branch(pc, off) : pc + 8;",
        0xA6: "pc = ((u32)r[dst] < (u32)imm) ? branch(pc, off) : pc + 8;",
        0xAE: "pc = ((u32)r[dst] < (u32)r[src]) ? branch(pc, off) : pc + 8;",
        0xBE: "pc = ((u32)r[dst] <= (u32)r[src]) ? branch(pc, off) : pc + 8;",
        0xC6: "pc = ((s32)(u32)r[dst] < (s32)(u32)imm) ? branch(pc, off) : pc + 8;",
        0xCE: "pc = ((s32)(u32)r[dst] < (s32)(u32)r[src]) ? branch(pc, off) : pc + 8;",
        0xDE: "pc = ((s32)(u32)r[dst] <= (s32)(u32)r[src]) ? branch(pc, off) : pc + 8;",
        0xC3: "if (bpf_load(ctx, r[dst], off, &value, 4)) return BAD_MEMORY; if (imm == 1) { u64 old = value; value = old + r[src]; if (bpf_store(ctx, r[dst], off, value, 4)) return BAD_MEMORY; r[src] = old; } else if (imm == 0) { value = value + r[src]; if (bpf_store(ctx, r[dst], off, value, 4)) return BAD_MEMORY; } else return BAD_OPCODE; pc += 8;",
        0xDB: "if (bpf_load(ctx, r[dst], off, &value, 8)) return BAD_MEMORY; if (imm == 0xf1) { u64 old = value; u64 n = (old == r[0]) ? r[src] : old; if (bpf_store(ctx, r[dst], off, n, 8)) return BAD_MEMORY; r[0] = old; } else if (imm == 1) { u64 old = value; value = old + r[src]; if (bpf_store(ctx, r[dst], off, value, 8)) return BAD_MEMORY; r[src] = old; } else if (imm == 0) { value = value + r[src]; if (bpf_store(ctx, r[dst], off, value, 8)) return BAD_MEMORY; } else return BAD_OPCODE; pc += 8;",
    }
    unsupported = opcodes - set(cases) - {0x00}
    if unsupported:
        fail("successor executor lacks observed opcode semantics: " +
             ",".join(f"0x{value:02x}" for value in sorted(unsupported)))
    if 0x00 in opcodes and 0x18 not in opcodes:
        fail("BPF continuation opcode exists without LDDW")
    for opcode, body in tuple(cases.items()):
        for error in ("BAD_EXEC", "BAD_MEMORY", "BAD_OPCODE", "BAD_CALL",
                      "BAD_PORTAL", "BAD_DIVIDE"):
            body = body.replace(f"return {error};", f"FAIL({error});")
        cases[opcode] = body
    counts = opcode_counts or {}
    block_opcodes = opcodes & {
        0x05, 0x15, 0x1d, 0x25, 0x2d, 0x3d, 0x55, 0x5d, 0x65, 0x6d,
        0x7d,
        0x07, 0x0f, 0x1f, 0x27, 0x2f, 0x47, 0x4f, 0x57, 0x5f, 0x67,
        0x6f, 0x77, 0x7f, 0x87, 0xa7, 0xaf, 0xb7, 0xbf, 0xc7, 0xcf,
    }
    block_emitted = "\n".join(
        f"        case 0x{opcode:02x}: {cases[opcode]} break;"
        for opcode in sorted(
            block_opcodes,
            key=lambda value: (-counts.get(value, 0), value)))
    emitted = "\n".join(
        f"        case 0x{opcode:02x}: {cases[opcode]} break;"
        for opcode in sorted(
            opcodes - {0x00} - block_opcodes,
            key=lambda value: (-counts.get(value, 0), value)))
    return f"""\
/* Generated from the authenticated tinyconfig canonical-BPF opcode profile. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef unsigned long long u64;
typedef signed int s32;
typedef long long s64;

enum {{ RIGHT_R = {RIGHT_READ}, RIGHT_W = {RIGHT_WRITE}, RIGHT_X = {RIGHT_EXECUTE} }};
enum {{ RESOURCE_ANY = 0, RESOURCE_BPF_CODE = 1, RESOURCE_NATIVE_CODE = 2,
        RESOURCE_DATA = 3, RESOURCE_STACK = 4, RESOURCE_PORTAL_TABLE = 5,
        RESOURCE_CONTEXT = 6, RESOURCE_PAGE_TABLE = 7,
        RESOURCE_ALLOCATOR_STATE = 8, RESOURCE_FREE_PAGE = 9,
        RESOURCE_ROOT_GRAPH = 10 }};
enum {{ OK = 0, FINISHED = 1, BAD_ARGUMENT = -1, BAD_EXEC = -2,
        BAD_MEMORY = -3, BAD_OPCODE = -4, BAD_CALL = -5,
        BAD_PORTAL = -6, BAD_DIVIDE = -7, OUT_OF_FUEL = -8,
        NOT_PORTAL = -9 }};
enum {{ PORTAL_BPF_TO_NATIVE = 1, PORTAL_NATIVE_TO_BPF = 2 }};
enum {{ PORTAL_ABI_DIRECT = {PORTAL_ABI_DIRECT},
        PORTAL_ABI_DYNAMIC_GS_LOAD64 = {PORTAL_ABI_DYNAMIC_GS_LOAD64},
        PORTAL_ABI_UNBOUND_DYNAMIC_IMMEDIATE =
            {PORTAL_ABI_UNBOUND_DYNAMIC_IMMEDIATE},
        PORTAL_ABI_STACK_POINTER_READ = {PORTAL_ABI_STACK_POINTER_READ},
        PORTAL_ABI_STACK_POINTER_WRITE = {PORTAL_ABI_STACK_POINTER_WRITE},
        PORTAL_ABI_STACK_CALL = {PORTAL_ABI_STACK_CALL},
        PORTAL_ABI_IRQ_STACK_CALL = {PORTAL_ABI_IRQ_STACK_CALL},
        PORTAL_ABI_USER_ACCESS_ENABLE = {PORTAL_ABI_USER_ACCESS_ENABLE},
        PORTAL_ABI_USER_ACCESS_DISABLE = {PORTAL_ABI_USER_ACCESS_DISABLE},
        PORTAL_ABI_USER_COPY_STRING = {PORTAL_ABI_USER_COPY_STRING},
        PORTAL_ABI_STACK_PASSTHROUGH_UNARY_CALL =
            {PORTAL_ABI_STACK_PASSTHROUGH_UNARY_CALL},
        PORTAL_ABI_DYNAMIC_GS_STORE = {PORTAL_ABI_DYNAMIC_GS_STORE},
        PORTAL_ABI_PAGE_CLEAR = {PORTAL_ABI_PAGE_CLEAR},
        PORTAL_ABI_USER_CLEAR = {PORTAL_ABI_USER_CLEAR} }};
enum {{ STACK_FRAME_BYTES = {stack_bytes}, MAX_CALL_DEPTH = {max_call_depth},
        MAX_EXECUTOR_STEPS = {max_steps},
        STACK_EXTENT_TABLE_SIZE = {len(slots)},
        STACK_EXTENT_TABLE_ENTRIES = {extent_entries},
        STACK_EXTENT_MAX_PROBE = {stack_extent_max_probe},
        BPF_PORTAL_TRAMPOLINE_RUNTIME_OFFSET =
            {portal_trampoline_runtime_offset},
        BPF_PORTAL_TRAMPOLINE_COUNT = {len(trampoline_indices)},
        LAPIC_EVENTS_TEMPLATE_ADDRESS = {lapic_events_template_address}ULL,
        LAPIC_TIMER_SHUTDOWN_ENTRY = {lapic_timer_shutdown_entry}ULL,
        PERCPU_LDDW_SRC = {target_successor_verifier.PERCPU_LDDW_SRC_REG},
        INTERRUPT_ENABLE_PORTAL = {interrupt_enable_portal} }};
#define INTERRUPT_ENABLE_IDENTITY_LOW {interrupt_enable_identity_low}ULL

struct ebpfos_successor_resource {{
    u64 virtual_start;
    u64 bytes;
    u8 *host_start;
    u64 epoch;
    u32 rights;
    u32 kind;
}};
#define MEMSET_ACCELERATOR_IDENTITY_LOW \
    0x{memset_accelerator_identity_low:016x}ULL
#define MEMCPY_ACCELERATOR_IDENTITY_LOW \
    0x{memcpy_accelerator_identity_low:016x}ULL
#define DATA_RESOURCE_CACHE_ENTRIES 16

struct ebpfos_successor_portal {{
    u64 target;
    u64 descriptor_identity_low;
    u64 semantic_target0;
    u64 semantic_target1;
    u32 index;
    u32 direction;
    u32 abi;
    u32 target_resource_index;
}};

struct ebpfos_successor_call_frame {{
    u64 return_pc;
    u64 r6;
    u64 r7;
    u64 r8;
    u64 r9;
    u64 r10;
}};

struct ebpfos_successor_machine {{
    u64 registers[11];
    u64 pc;
    u32 base_depth;
    u32 saved_depth;
    u32 valid;
    u32 reserved;
}};

struct ebpfos_successor_context {{
    struct ebpfos_successor_resource *resources;
    struct ebpfos_successor_portal *portals;
    u64 resource_count;
    u64 portal_count;
    u64 epoch;
    u64 runtime_authority_profile;
    u64 stack_virtual_start;
    u64 stack_bytes;
    u64 fuel;
    volatile u32 depth;
    volatile u32 active;
    u64 percpu_template_start;
    u64 percpu_instance_start;
    u64 percpu_bytes;
    u64 percpu_delta;
    u64 gdt_address;
    u64 tss_address;
    u64 gdt_limit;
    u64 tss_selector;
    u64 executed_steps;
    u64 portal_invocations;
    u64 last_portal;
    u64 last_portal_identity_low;
    u64 data_loads;
    u64 data_stores;
    u64 last_load_address;
    u64 last_load_resource_index;
    u64 last_load_bytes;
    u64 last_store_address;
    u64 last_store_resource_index;
    u64 last_store_before;
    u64 last_store_after;
    u64 last_store_bytes;
    u64 fault_pc;
    u64 fault_address;
    u64 fault_bytes;
    u64 native_entry_portal;
    u64 fetch_resource_index;
    u64 stack_resource_index;
    u64 portal_trampoline_resource_index;
    u64 load_resource_cache[DATA_RESOURCE_CACHE_ENTRIES];
    u64 store_resource_cache[DATA_RESOURCE_CACHE_ENTRIES];
    struct ebpfos_successor_call_frame calls[MAX_CALL_DEPTH];
}};

struct ebpfos_successor_invocation {{ u64 arguments[5]; u64 value; }};
struct ebpfos_successor_jit_program {{
    u64 entry, insnsi, role_type;
    u32 method_id, reserved;
}};
extern u64 __ebpfos_successor_jit_program_count;
extern struct ebpfos_successor_jit_program
    __ebpfos_successor_jit_programs[64];
struct ebpfos_successor_native_frame {{
    u64 rax, rdi, rsi, rdx, rcx, r8, r9, rip;
}};

struct ebpfos_successor_verifier_job {{
    u64 program;
    u64 program_bytes;
    u64 portal_count;
    u64 stack_bytes;
    u64 max_steps;
    u32 max_call_depth;
    u32 reserved;
    u64 runtime_authority_profile;
    u64 percpu_template_start;
    u64 percpu_bytes;
}};

struct ebpfos_successor_stack_extent {{
    u32 offset_plus_one;
    u16 bytes;
    u16 reserved;
}};

static const struct ebpfos_successor_stack_extent
    successor_stack_extents[STACK_EXTENT_TABLE_SIZE] = {{
{extent_initializers}
}};

static const u32 successor_bpf_portal_indices[
    BPF_PORTAL_TRAMPOLINE_COUNT ? BPF_PORTAL_TRAMPOLINE_COUNT : 1] = {{
{trampoline_initializers}
}};

extern u64 __ebpfos_successor_runtime_virtual_base;

/* The launch lane records the first Linux-style error return before callers
 * propagate or translate it.  This is generic executor provenance for the
 * fail-fast tuple, not an exec/VFS policy decision. */
__attribute__((section(".data.successor.executor"), used))
volatile u64 __ebpfos_successor_first_error_pc;
__attribute__((section(".data.successor.executor"), used))
volatile u64 __ebpfos_successor_first_error_value;
__attribute__((section(".data.successor.executor"), used))
volatile u64 __ebpfos_successor_first_error_registers[11];
__attribute__((section(".data.successor.executor"), used))
volatile u64 __ebpfos_successor_error_trace_active;
__attribute__((section(".data.successor.executor"), used))
volatile u64 __ebpfos_successor_error_trace_count;
__attribute__((section(".data.successor.executor"), used))
volatile u64 __ebpfos_successor_error_trace_pcs[64];
__attribute__((section(".data.successor.executor"), used))
volatile u64 __ebpfos_successor_error_trace_depths[64];
__attribute__((section(".data.successor.executor"), used))
volatile u64 __ebpfos_successor_error_trace_values[64];
__attribute__((section(".data.successor.executor"), used))
volatile u64 __ebpfos_successor_error_trace_portals[64];

enum {{ TRANSACTION_EMPTY = 0, TRANSACTION_SOURCE = 1,
        TRANSACTION_REPLACEMENT = 2, TRANSACTION_ROLLED_BACK = 3,
        TRANSACTION_COMPLETE = 4 }};
enum {{ TRANSACTION_MAGIC = 0x454250464f535458ULL,
        TRANSACTION_VERSION = 1 }};

/* This typed state is placed in the successor-owned root-graph arena.  The
 * source/replacement bindings are compiler-generated inputs; this executor
 * only provides the bounded all-CPU publication mechanism. */
struct ebpfos_successor_transaction_state {{
    volatile u64 magic;
    volatile u64 version;
    volatile u64 phase;
    volatile u64 epoch;
    volatile u64 target;
    volatile u64 source_target;
    volatile u64 replacement_target;
    volatile u64 source_digest[4];
    volatile u64 replacement_digest[4];
    volatile u64 saved_target;
    volatile u64 saved_digest[4];
    volatile u64 abstract_state;
    volatile u64 saved_abstract_state;
    volatile u64 acknowledged_epoch[4];
    volatile u64 source_calls[4];
    volatile u64 replacement_calls[4];
    volatile u64 commits;
    volatile u64 rollbacks;
    volatile u64 exact_rollback;
    volatile u64 failure;
}};

enum {{ APPLICATION_STATE_MAGIC = 0x454250464f534150ULL,
        APPLICATION_STATE_VERSION = 1, APPLICATION_RESUMED = 1 }};

struct ebpfos_successor_application_state {{
    volatile u64 magic;
    volatile u32 version;
    volatile u32 header_bytes;
    volatile u32 page_record_bytes;
    volatile u32 page_capacity;
    volatile u32 page_count;
    volatile u32 donor_pid;
    volatile u32 donor_tgid;
    volatile u32 retired;
    volatile u32 resume_state;
    volatile u64 user_rip;
    volatile u64 user_rsp;
    volatile u64 user_rflags;
    volatile u64 user_rax;
    volatile u64 user_rbx;
    volatile u64 user_rcx;
    volatile u64 user_rdx;
    volatile u64 user_rsi;
    volatile u64 user_rdi;
    volatile u64 user_rbp;
    volatile u64 user_r8;
    volatile u64 user_r9;
    volatile u64 user_r10;
    volatile u64 user_r11;
    volatile u64 user_r12;
    volatile u64 user_r13;
    volatile u64 user_r14;
    volatile u64 user_r15;
    volatile u64 user_cs;
    volatile u64 user_ss;
    volatile u64 copied_bytes;
    volatile u64 allocator_pages_consumed;
    volatile u64 donor_pages_poisoned;
    volatile u64 donor_pages_reclaimed;
    volatile u64 donor_fault_address;
    volatile u64 user_fs_base;
    volatile u64 user_gs_base;
}};

/* kernel_execve writes this architecture frame at the linker-generated
 * task_pt_regs boundary.  The universal executor only translates that
 * machine frame into its verified iretq state; exec/VFS/MM policy stays in
 * canonical Linux components. */
struct ebpfos_successor_x86_pt_regs {{
    u64 r15, r14, r13, r12, bp, bx;
    u64 r11, r10, r9, r8, ax, cx, dx, si, di, orig_ax;
    u64 ip, cs, flags, sp, ss;
}};

void __ebpfos_successor_application_resume(
    struct ebpfos_successor_application_state *state)
    __attribute__((noreturn));
void __ebpfos_successor_user_clear_tail(u64 target, u64 result,
                                        u64 fill, u64 count,
                                        u64 destination);
int __ebpfos_successor_record_native_portal_failure(
    struct ebpfos_successor_native_frame *frame, int status,
    struct ebpfos_successor_context *ctx);

static int run(struct ebpfos_successor_context *ctx, u64 entry,
               struct ebpfos_successor_invocation *out, u32 nested,
               struct ebpfos_successor_machine *machine);
extern u64 __ebpfos_successor_component_probe_fuel;
extern u64 __ebpfos_successor_memset_component;
extern u64 __ebpfos_successor_memset_component_identity_low;
extern u64 __ebpfos_successor_memcpy_component;
extern u64 __ebpfos_successor_memcpy_component_identity_low;

static u16 get16(const u8 *p) {{ return (u16)p[0] | (u16)p[1] << 8; }}
static u32 get32(const u8 *p) {{
    return (u32)p[0] | (u32)p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24;
}}
static u64 get64(const u8 *p) {{
    return (u64)get32(p) | (u64)get32(p + 4) << 32;
}}
static void put16(u8 *p, u16 value) {{
    p[0] = (u8)value; p[1] = (u8)(value >> 8);
}}
static void put32(u8 *p, u32 value) {{
    put16(p, (u16)value); put16(p + 2, (u16)(value >> 16));
}}
static void put64(u8 *p, u64 value) {{
    put32(p, (u32)value); put32(p + 4, (u32)(value >> 32));
}}
static int read_scalar(const u8 *p, u32 bytes, u64 *value) {{
    switch (bytes) {{
    case 1: *value = p[0]; return OK;
    case 2: *value = get16(p); return OK;
    case 4: *value = get32(p); return OK;
    case 8: *value = get64(p); return OK;
    default: return BAD_MEMORY;
    }}
}}
static int write_scalar(u8 *p, u32 bytes, u64 value) {{
    switch (bytes) {{
    case 1: p[0] = (u8)value; return OK;
    case 2: put16(p, (u16)value); return OK;
    case 4: put32(p, (u32)value); return OK;
    case 8: put64(p, value); return OK;
    default: return BAD_MEMORY;
    }}
}}
static u64 branch(u64 pc, short off) {{ return pc + 8 + (s64)off * 8; }}
static u16 swap16(u16 x) {{ return (u16)((x << 8) | (x >> 8)); }}
static u32 swap32(u32 x) {{ return __builtin_bswap32(x); }}
static u64 swap64(u64 x) {{ return __builtin_bswap64(x); }}

static u8 *resolve_with_index(struct ebpfos_successor_context *ctx,
                              u64 address, u64 bytes, u32 rights, u32 kind,
                              u64 *resource_index)
{{
    u64 low = 0;
    u64 high = ctx->resource_count;
    if (!bytes || address + bytes < address)
        return (u8 *)0;
    while (low < high) {{
        u64 middle = low + (high - low) / 2;
        struct ebpfos_successor_resource *r = &ctx->resources[middle];
        u64 offset;
        if (address < r->virtual_start) {{
            high = middle;
            continue;
        }}
        offset = address - r->virtual_start;
        if (offset >= r->bytes) {{
            low = middle + 1;
            continue;
        }}
        if (bytes > r->bytes - offset || r->epoch != ctx->epoch ||
            (r->rights & rights) != rights ||
            (kind != RESOURCE_ANY && r->kind != kind))
            return (u8 *)0;
        if (resource_index) *resource_index = middle;
        return r->host_start + offset;
    }}
    return (u8 *)0;
}}

static u8 *resolve(struct ebpfos_successor_context *ctx, u64 address,
                   u64 bytes, u32 rights, u32 kind)
{{
    return resolve_with_index(ctx, address, bytes, rights, kind, (u64 *)0);
}}

static __attribute__((always_inline)) inline u8 *resolve_cached(
        struct ebpfos_successor_context *ctx, u64 address, u64 bytes,
        u32 rights, u32 kind, u64 *resource_index)
{{
    u64 index = *resource_index;
    if (bytes && address + bytes >= address && index < ctx->resource_count) {{
        struct ebpfos_successor_resource *r = &ctx->resources[index];
        if (address >= r->virtual_start) {{
            u64 offset = address - r->virtual_start;
            if (offset < r->bytes && bytes <= r->bytes - offset &&
                r->epoch == ctx->epoch && (r->rights & rights) == rights &&
                (kind == RESOURCE_ANY || r->kind == kind))
                return r->host_start + offset;
        }}
    }}
    return resolve_with_index(ctx, address, bytes, rights, kind,
                              resource_index);
}}

static int accelerate_memset(struct ebpfos_successor_context *ctx,
                             u64 address, u8 value, u64 bytes)
{{
    u64 resource_index = ctx->last_store_resource_index;
    u8 *destination;
    if (!bytes) return 1;
    destination = resolve_cached(ctx, address, bytes, RIGHT_W, RESOURCE_ANY,
                                 &resource_index);
    if (!destination) return 0;
    ctx->last_store_resource_index = resource_index;
    /* This is a policy-free JIT emit for the exact admitted canonical memset
     * component.  Full-range authority is checked before the machine effect;
     * calls spanning resource boundaries fall back to canonical BPF. */
    __asm__ __volatile__("rep stosb"
                         : "+D"(destination), "+c"(bytes)
                         : "a"(value) : "memory");
    return 1;
}}

static int accelerate_memcpy(struct ebpfos_successor_context *ctx,
                             u64 destination_address, u64 source_address,
                             u64 bytes)
{{
    u64 destination_index = ctx->last_store_resource_index;
    u64 source_index = ctx->last_load_resource_index;
    u8 *destination, *source;
    if (!bytes) return 1;
    destination = resolve_cached(ctx, destination_address, bytes, RIGHT_W,
                                 RESOURCE_ANY, &destination_index);
    source = resolve_cached(ctx, source_address, bytes, RIGHT_R,
                            RESOURCE_ANY, &source_index);
    if (!destination || !source) return 0;
    ctx->last_store_resource_index = destination_index;
    ctx->last_load_resource_index = source_index;
    /* This is the policy-free JIT emit for the exact admitted canonical
     * LLVM memcpy component.  Both complete ranges retain current-epoch
     * authority; cross-resource copies fall back to canonical BPF. */
    __asm__ __volatile__("rep movsb"
                         : "+D"(destination), "+S"(source), "+c"(bytes)
                         : : "memory");
    return 1;
}}

static int percpu_lddw(struct ebpfos_successor_context *ctx, u64 template,
                       u64 *instance)
{{
    u64 offset;
    if (!ctx->percpu_bytes || template < ctx->percpu_template_start)
        return BAD_MEMORY;
    offset = template - ctx->percpu_template_start;
    if (offset >= ctx->percpu_bytes ||
        ctx->percpu_instance_start + offset < ctx->percpu_instance_start)
        return BAD_MEMORY;
    *instance = ctx->percpu_instance_start + offset;
    return OK;
}}

static int percpu_gs_address(struct ebpfos_successor_context *ctx,
                             u64 operand, u64 bytes, u64 *address)
{{
    u64 offset;
    if (!bytes || bytes > ctx->percpu_bytes)
        return BAD_MEMORY;
    if (operand < ctx->percpu_bytes) {{
        /* Clang may lower a GS memory operand to its unit-relative
         * displacement rather than a relocated template pointer. */
        offset = operand;
    }} else if (operand >= ctx->percpu_template_start &&
               operand - ctx->percpu_template_start < ctx->percpu_bytes) {{
        offset = operand - ctx->percpu_template_start;
    }} else if (operand >= ctx->percpu_instance_start &&
               operand - ctx->percpu_instance_start < ctx->percpu_bytes) {{
        offset = operand - ctx->percpu_instance_start;
    }} else {{
        return BAD_MEMORY;
    }}
    if (offset > ctx->percpu_bytes - bytes ||
        ctx->percpu_instance_start + offset < ctx->percpu_instance_start)
        return BAD_MEMORY;
    *address = ctx->percpu_instance_start + offset;
    return OK;
}}

static __attribute__((always_inline)) inline int fetch(
        struct ebpfos_successor_context *ctx, u64 pc, u8 out[8])
{{
    u8 *source = resolve_cached(
        ctx, pc, 8, RIGHT_R | RIGHT_X, RESOURCE_BPF_CODE,
        &ctx->fetch_resource_index);
    if (!source || (pc & 7)) return BAD_EXEC;
    put64(out, get64(source));
    return OK;
}}

static __attribute__((always_inline)) inline u32 data_resource_cache_slot(
        u64 address)
{{
    return (u32)(((address >> 6) ^ (address >> 12)) &
                 (DATA_RESOURCE_CACHE_ENTRIES - 1));
}}

static __attribute__((always_inline)) inline u8 *data_resource_cache_hit(
        struct ebpfos_successor_context *ctx, u64 address, u64 bytes,
        u32 rights, u64 resource_index)
{{
    struct ebpfos_successor_resource *resource;
    u64 offset;
    if (!bytes || address + bytes < address ||
        resource_index >= ctx->resource_count)
        return (u8 *)0;
    resource = &ctx->resources[resource_index];
    if (address < resource->virtual_start)
        return (u8 *)0;
    offset = address - resource->virtual_start;
    if (offset >= resource->bytes || bytes > resource->bytes - offset ||
        resource->epoch != ctx->epoch ||
        (resource->rights & rights) != rights)
        return (u8 *)0;
    return resource->host_start + offset;
}}

static int load(struct ebpfos_successor_context *ctx, u64 base, short offset,
                u64 *value, u32 bytes)
{{
    u64 address = base + (s64)offset;
    u64 resource_index;
    u32 cache_slot;
    u8 *source;
    if (((s64)offset < 0 && address > base) ||
        ((s64)offset >= 0 && address < base)) return BAD_MEMORY;
    cache_slot = data_resource_cache_slot(address);
    resource_index = ctx->load_resource_cache[cache_slot];
    source = resolve_cached(ctx, address, bytes, RIGHT_R, RESOURCE_ANY,
                            &resource_index);
    if (!source) {{
        ctx->fault_address = address;
        ctx->fault_bytes = bytes;
        return BAD_MEMORY;
    }}
    ctx->load_resource_cache[cache_slot] = resource_index;
    if (read_scalar(source, bytes, value)) return BAD_MEMORY;
    /* This index is executor cache state, not diagnostic provenance.  Keep it
     * hot for the runtime path even when successful-access diagnostics are
     * disabled outside the bounded component probe. */
    ctx->last_load_resource_index = resource_index;
    /* Successful-access provenance is consumed by the bounded component
     * probe.  Runtime failures already publish fault_pc/address/bytes, so do
     * not turn every admitted OS-state access into a diagnostic state write. */
    if (ctx->fuel <= __ebpfos_successor_component_probe_fuel) {{
        ++ctx->data_loads;
        ctx->last_load_address = address;
        ctx->last_load_resource_index = resource_index;
        ctx->last_load_bytes = bytes;
    }}
    return OK;
}}

static __attribute__((always_inline)) inline int bpf_load(
        struct ebpfos_successor_context *ctx, u64 base, short offset,
        u64 *value, u32 bytes)
{{
    u64 address = base + (s64)offset;
    u64 resource_index;
    u32 cache_slot;
    u8 *source;
    if (((s64)offset < 0 && address > base) ||
        ((s64)offset >= 0 && address < base)) return BAD_MEMORY;
    cache_slot = data_resource_cache_slot(address);
    resource_index = ctx->load_resource_cache[cache_slot];
    source = data_resource_cache_hit(ctx, address, bytes, RIGHT_R,
                                     resource_index);
    if (!source && resource_index != ctx->last_load_resource_index) {{
        resource_index = ctx->last_load_resource_index;
        source = data_resource_cache_hit(ctx, address, bytes, RIGHT_R,
                                         resource_index);
        if (source)
            ctx->load_resource_cache[cache_slot] = resource_index;
    }}
    if (!source)
        return load(ctx, base, offset, value, bytes);
    if (read_scalar(source, bytes, value)) return BAD_MEMORY;
    ctx->last_load_resource_index = resource_index;
    if (ctx->fuel <= __ebpfos_successor_component_probe_fuel) {{
        ++ctx->data_loads;
        ctx->last_load_address = address;
        ctx->last_load_resource_index = resource_index;
        ctx->last_load_bytes = bytes;
    }}
    return OK;
}}

static int store(struct ebpfos_successor_context *ctx, u64 base, short offset,
                 u64 value, u32 bytes)
{{
    u64 address = base + (s64)offset;
    u64 resource_index, before = 0, after = 0;
    u32 cache_slot;
    u8 *destination;
    if (((s64)offset < 0 && address > base) ||
        ((s64)offset >= 0 && address < base)) return BAD_MEMORY;
    cache_slot = data_resource_cache_slot(address);
    resource_index = ctx->store_resource_cache[cache_slot];
    destination = resolve_cached(ctx, address, bytes, RIGHT_W, RESOURCE_ANY,
                                 &resource_index);
    if (!destination) {{
        ctx->fault_address = address;
        ctx->fault_bytes = bytes;
        return BAD_MEMORY;
    }}
    ctx->store_resource_cache[cache_slot] = resource_index;
    /* As with loads, resource selection is live executor cache state. */
    ctx->last_store_resource_index = resource_index;
    if (ctx->fuel <= __ebpfos_successor_component_probe_fuel) {{
        if (read_scalar(destination, bytes, &before) ||
            write_scalar(destination, bytes, value) ||
            read_scalar(destination, bytes, &after))
            return BAD_MEMORY;
        ++ctx->data_stores;
        ctx->last_store_address = address;
        ctx->last_store_resource_index = resource_index;
        ctx->last_store_before = before;
        ctx->last_store_after = after;
        ctx->last_store_bytes = bytes;
    }} else if (write_scalar(destination, bytes, value)) {{
        return BAD_MEMORY;
    }}
    return OK;
}}

static __attribute__((always_inline)) inline int bpf_store(
        struct ebpfos_successor_context *ctx, u64 base, short offset,
        u64 value, u32 bytes)
{{
    u64 address = base + (s64)offset;
    u64 resource_index, before = 0, after = 0;
    u32 cache_slot;
    u8 *destination;
    if (((s64)offset < 0 && address > base) ||
        ((s64)offset >= 0 && address < base)) return BAD_MEMORY;
    cache_slot = data_resource_cache_slot(address);
    resource_index = ctx->store_resource_cache[cache_slot];
    destination = data_resource_cache_hit(ctx, address, bytes, RIGHT_W,
                                          resource_index);
    if (!destination && resource_index != ctx->last_store_resource_index) {{
        resource_index = ctx->last_store_resource_index;
        destination = data_resource_cache_hit(ctx, address, bytes, RIGHT_W,
                                              resource_index);
        if (destination)
            ctx->store_resource_cache[cache_slot] = resource_index;
    }}
    if (!destination)
        return store(ctx, base, offset, value, bytes);
    ctx->last_store_resource_index = resource_index;
    if (ctx->fuel <= __ebpfos_successor_component_probe_fuel) {{
        if (read_scalar(destination, bytes, &before) ||
            write_scalar(destination, bytes, value) ||
            read_scalar(destination, bytes, &after))
            return BAD_MEMORY;
        ++ctx->data_stores;
        ctx->last_store_address = address;
        ctx->last_store_resource_index = resource_index;
        ctx->last_store_before = before;
        ctx->last_store_after = after;
        ctx->last_store_bytes = bytes;
    }} else if (write_scalar(destination, bytes, value)) {{
        return BAD_MEMORY;
    }}
    return OK;
}}

static int bpf_executable(struct ebpfos_successor_context *ctx, u64 target)
{{ return resolve_cached(ctx, target, 8, RIGHT_R | RIGHT_X,
                         RESOURCE_BPF_CODE,
                         &ctx->fetch_resource_index) ? OK : BAD_EXEC; }}

static int successor_quiesce_inherited_lapic_timer(
        struct ebpfos_successor_context *ctx)
{{
    struct ebpfos_successor_invocation invocation = {{ {{0}}, 0 }};
    u64 event, handler, shutdown;
    int status;
    if (!ctx || !__ebpfos_successor_runtime_virtual_base ||
        !LAPIC_EVENTS_TEMPLATE_ADDRESS || !LAPIC_TIMER_SHUTDOWN_ENTRY ||
        LAPIC_EVENTS_TEMPLATE_ADDRESS >
            (u64)-1 - __ebpfos_successor_runtime_virtual_base ||
        LAPIC_TIMER_SHUTDOWN_ENTRY >
            (u64)-1 - __ebpfos_successor_runtime_virtual_base)
        return BAD_ARGUMENT;
    event = __ebpfos_successor_runtime_virtual_base +
        LAPIC_EVENTS_TEMPLATE_ADDRESS;
    if (ctx->percpu_delta > (u64)-1 - event) return BAD_ARGUMENT;
    event += ctx->percpu_delta;
    status = load(ctx, event, 0, &handler, 8);
    if (status || handler) return status;
    shutdown = __ebpfos_successor_runtime_virtual_base +
        LAPIC_TIMER_SHUTDOWN_ENTRY;
    if (bpf_executable(ctx, shutdown)) return BAD_EXEC;
    ctx->fuel = MAX_EXECUTOR_STEPS;
    invocation.arguments[0] = event;
    status = run(ctx, shutdown, &invocation, 0,
                 (struct ebpfos_successor_machine *)0);
    if (status) return status;
    return (s64)invocation.value ? (int)(s64)invocation.value : OK;
}}

static int native_executable(struct ebpfos_successor_context *ctx, u64 target)
{{ return resolve(ctx, target, 1, RIGHT_R | RIGHT_X,
                  RESOURCE_NATIVE_CODE) ? OK : BAD_EXEC; }}

/* The upstream kernel calls prog->bpf_func(ctx, prog->insnsi).  An admitted
 * entrypoint supplies those operands; this bridge does not select a role. */
struct bpf_insn;
typedef unsigned int (*upstream_jit_fn)(
    const void *, const struct bpf_insn *);

__attribute__((section(".text.successor.executor"), used, noinline))
int __ebpfos_successor_invoke_upstream_jit(
        struct ebpfos_successor_context *ctx, u64 entry, u64 insnsi,
        const void *program_ctx, u32 *result)
{{
    const u8 *instructions;
    upstream_jit_fn invoke;
    if (!ctx || !result || !entry || !insnsi ||
        native_executable(ctx, entry))
        return BAD_EXEC;
    instructions = resolve(ctx, insnsi, 8, RIGHT_R, RESOURCE_ANY);
    if (!instructions) return BAD_EXEC;
    invoke = (upstream_jit_fn)(unsigned long)entry;
    *result = invoke(program_ctx, (const struct bpf_insn *)instructions);
    return OK;
}}
/* Ordinal is the published entrypoint-program-set position, not a new role
 * namespace.  The caller owns the typed frame and admission decision. */
__attribute__((section(".text.successor.executor"), used, noinline))
int __ebpfos_successor_invoke_published_jit(
        struct ebpfos_successor_context *ctx, u32 ordinal,
        const void *frame, u32 *result)
{{
    const struct ebpfos_successor_jit_program *program;
    if (!frame || __ebpfos_successor_jit_program_count > 64 ||
        ordinal >= __ebpfos_successor_jit_program_count)
        return BAD_EXEC;
    program = &__ebpfos_successor_jit_programs[ordinal];
    return __ebpfos_successor_invoke_upstream_jit(
        ctx, program->entry, program->insnsi, frame, result);
}}

/* Select by the admitted role and method, never by an assumed set order. */
__attribute__((section(".text.successor.executor"), used, noinline))
int __ebpfos_successor_invoke_published_role(
        struct ebpfos_successor_context *ctx, u64 role_type, u32 method_id,
        const void *frame, u32 *result)
{{
    u32 ordinal;
    if (!ctx || !frame || !result || !role_type ||
        __ebpfos_successor_jit_program_count > 64)
        return BAD_EXEC;
    for (ordinal = 0;
         ordinal < __ebpfos_successor_jit_program_count; ++ordinal) {{
        const struct ebpfos_successor_jit_program *program =
            &__ebpfos_successor_jit_programs[ordinal];
        if (program->role_type == role_type &&
            program->method_id == method_id)
            return __ebpfos_successor_invoke_published_jit(
                ctx, ordinal, frame, result);
    }}
    return BAD_EXEC;
}}


static int indexed_executable(struct ebpfos_successor_context *ctx,
                              u64 target, u32 kind, u32 resource_index)
{{
    struct ebpfos_successor_resource *resource;
    u64 offset;
    if (resource_index >= ctx->resource_count) return BAD_EXEC;
    resource = &ctx->resources[resource_index];
    if (target < resource->virtual_start) return BAD_EXEC;
    offset = target - resource->virtual_start;
    if (offset >= resource->bytes || resource->epoch != ctx->epoch ||
        (resource->rights & (RIGHT_R | RIGHT_X)) !=
            (RIGHT_R | RIGHT_X) || resource->kind != kind)
        return BAD_EXEC;
    return OK;
}}

static int stack_clear_bytes(u64 target)
{{
    const struct ebpfos_successor_stack_extent *extent;
    u64 relative;
    u32 index, key, probe;
    if (!STACK_EXTENT_TABLE_ENTRIES) return STACK_FRAME_BYTES;
    if (target < __ebpfos_successor_runtime_virtual_base) return -1;
    relative = target - __ebpfos_successor_runtime_virtual_base;
    if ((relative & 7) || relative >= 0xffffffffULL) return -1;
    key = (u32)relative + 1;
    index = ((u32)(relative >> 3) * 2654435761U) &
            (STACK_EXTENT_TABLE_SIZE - 1);
    for (probe = 0; probe <= STACK_EXTENT_MAX_PROBE; ++probe) {{
        extent = &successor_stack_extents[index];
        if (!extent->offset_plus_one) return -1;
        if (extent->offset_plus_one == key) return extent->bytes;
        index = (index + 1) & (STACK_EXTENT_TABLE_SIZE - 1);
    }}
    return -1;
}}

static int clear_stack_frame(struct ebpfos_successor_context *ctx, u32 frame,
                             u32 bytes)
{{
    u64 frame_end;
    u64 words;
    u8 *destination;
    if (bytes > STACK_FRAME_BYTES || (bytes & 7)) return BAD_MEMORY;
    if (!bytes) return OK;
    frame_end = ctx->stack_virtual_start +
                (u64)(frame + 1) * STACK_FRAME_BYTES;
    destination = resolve_cached(
        ctx, frame_end - bytes, bytes, RIGHT_R | RIGHT_W, RESOURCE_STACK,
        &ctx->stack_resource_index);
    words = bytes / sizeof(u64);
    if (!destination) return BAD_MEMORY;
    /* Stack zeroing is executor hygiene required by the admitted verifier
     * profile, not an OS semantic.  The generated exact-entry table supplies
     * the conservative verifier-reachable extent for this subprogram. */
    __asm__ __volatile__("rep stosq"
                         : "+D"(destination), "+c"(words)
                         : "a"(0ULL) : "memory");
    return OK;
}}

static int enter(struct ebpfos_successor_context *ctx, u64 r[11], u64 *pc,
                 u64 target)
{{
    struct ebpfos_successor_call_frame *frame;
    int clear_bytes;
    if (ctx->depth >= MAX_CALL_DEPTH || bpf_executable(ctx, target) ||
        (u64)(ctx->depth + 2) * STACK_FRAME_BYTES > ctx->stack_bytes)
        return BAD_CALL;
    clear_bytes = stack_clear_bytes(target);
    if (clear_bytes < 0) return BAD_CALL;
    if (clear_stack_frame(ctx, ctx->depth + 1, (u32)clear_bytes))
        return BAD_MEMORY;
    frame = &ctx->calls[ctx->depth];
    frame->return_pc = *pc + 8;
    frame->r6 = r[6]; frame->r7 = r[7]; frame->r8 = r[8];
    frame->r9 = r[9]; frame->r10 = r[10];
    ++ctx->depth;
    r[10] = ctx->stack_virtual_start +
            (u64)(ctx->depth + 1) * STACK_FRAME_BYTES;
    *pc = target;
    return OK;
}}

static int leave(struct ebpfos_successor_context *ctx, u64 r[11], u64 *pc,
                 u32 base_depth)
{{
    struct ebpfos_successor_call_frame *frame;
    u32 i;
    if (__ebpfos_successor_error_trace_active &&
        (s64)r[0] < 0 && (s64)r[0] >= -4095) {{
        u64 trace_index = __ebpfos_successor_error_trace_count++ & 63;
        if (!__ebpfos_successor_first_error_pc) {{
            u32 register_index;
            __ebpfos_successor_first_error_pc = *pc;
            __ebpfos_successor_first_error_value = r[0];
            for (register_index = 0; register_index != 11;
                 ++register_index)
                __ebpfos_successor_first_error_registers[register_index] =
                    r[register_index];
        }}
        __ebpfos_successor_error_trace_pcs[trace_index] = *pc;
        __ebpfos_successor_error_trace_depths[trace_index] = ctx->depth;
        __ebpfos_successor_error_trace_values[trace_index] = r[0];
        __ebpfos_successor_error_trace_portals[trace_index] =
            ctx->last_portal;
    }}
    if (ctx->depth == base_depth) return FINISHED;
    frame = &ctx->calls[--ctx->depth];
    *pc = frame->return_pc;
    r[6] = frame->r6; r[7] = frame->r7; r[8] = frame->r8;
    r[9] = frame->r9; r[10] = frame->r10;
    for (i = 1; i <= 5; ++i) r[i] = 0;
    return OK;
}}

typedef u64 (*native_portal_fn)(u64, u64, u64, u64, u64);
typedef u64 (*native_unary_portal_fn)(u64);

static __attribute__((noinline)) int invoke_portal_slow(
        struct ebpfos_successor_context *ctx, u64 r[11], u32 index)
{{
    struct ebpfos_successor_portal *portal;
    struct ebpfos_successor_invocation nested_invocation = {{{{0}}, 0}};
    struct ebpfos_successor_portal *nested_portal;
    native_unary_portal_fn invoke_unary;
    u8 *encoding, *clear_destination;
    u8 *copy_destination_resource, *copy_source_resource;
    u64 target, stack_pointer, value;
    u64 copy_count, copy_destination, copy_source;
    u64 callback, irq_stack, pt_regs, duplicate_irq_stack, saved_stack;
    s64 relative;
    u32 nested_index;
    int status;
    if (index >= ctx->portal_count) return BAD_PORTAL;
    portal = &ctx->portals[index];
    if (portal->index != index || portal->direction != PORTAL_BPF_TO_NATIVE ||
        indexed_executable(ctx, portal->target, RESOURCE_NATIVE_CODE,
                           portal->target_resource_index))
        return BAD_PORTAL;
    if (portal->abi == PORTAL_ABI_DIRECT) return BAD_PORTAL;
    if (portal->abi == PORTAL_ABI_STACK_POINTER_READ) {{
        if (portal->semantic_target0 || portal->semantic_target1)
            return BAD_PORTAL;
        r[0] = r[10];
    }} else if (portal->abi == PORTAL_ABI_STACK_POINTER_WRITE) {{
        if (portal->semantic_target0 || portal->semantic_target1)
            return BAD_PORTAL;
        if (ctx->stack_virtual_start + ctx->stack_bytes <
                ctx->stack_virtual_start ||
            r[1] < ctx->stack_virtual_start ||
            r[1] > ctx->stack_virtual_start + ctx->stack_bytes ||
            (r[1] & 7))
            return BAD_MEMORY;
        r[10] = r[1];
        r[0] = 0;
    }} else if (portal->abi == PORTAL_ABI_USER_ACCESS_ENABLE) {{
        if (portal->semantic_target0 || portal->semantic_target1)
            return BAD_PORTAL;
        __asm__ __volatile__("stac" ::: "memory");
        r[0] = 0;
    }} else if (portal->abi == PORTAL_ABI_USER_ACCESS_DISABLE) {{
        if (portal->semantic_target0 || portal->semantic_target1)
            return BAD_PORTAL;
        __asm__ __volatile__("clac" ::: "memory");
        r[0] = 0;
    }} else if (portal->abi == PORTAL_ABI_USER_COPY_STRING) {{
        if (portal->semantic_target0 || portal->semantic_target1 ||
            ctx->stack_virtual_start + ctx->stack_bytes <
                ctx->stack_virtual_start ||
            r[5] < ctx->stack_virtual_start ||
            r[5] > ctx->stack_virtual_start + ctx->stack_bytes ||
            (r[5] & 7))
            return BAD_PORTAL;
        if (!resolve(ctx, r[1], 32, RIGHT_R | RIGHT_W, RESOURCE_STACK)) {{
            ctx->fault_address = r[1];
            ctx->fault_bytes = 32;
            return BAD_MEMORY;
        }}
        copy_count = r[2];
        copy_destination = r[3];
        copy_source = r[4];
        copy_destination_resource = copy_count ? resolve(
            ctx, copy_destination, copy_count, RIGHT_R | RIGHT_W,
            RESOURCE_ANY) : (u8 *)(unsigned long)copy_destination;
        copy_source_resource = copy_count ? resolve(
            ctx, copy_source, copy_count, RIGHT_R, RESOURCE_ANY) :
            (u8 *)(unsigned long)copy_source;
        /* The descriptor is shared by Linux's kernel memcpy and uaccess
         * call sites.  Admit either two successor-owned resources or exactly
         * one bounded user range; never let two unowned ranges authorize one
         * another.  Hardware faults on the user side re-enter the generated
         * universal root and canonical page-fault component. */
        if (!copy_destination_resource &&
            (copy_destination >= 0x0000800000000000ULL ||
             copy_count > 0x0000800000000000ULL - copy_destination)) {{
            ctx->fault_address = copy_destination;
            ctx->fault_bytes = copy_count;
            return BAD_MEMORY;
        }}
        if (!copy_source_resource &&
            (copy_source >= 0x0000800000000000ULL ||
             copy_count > 0x0000800000000000ULL - copy_source)) {{
            ctx->fault_address = copy_source;
            ctx->fault_bytes = copy_count;
            return BAD_MEMORY;
        }}
        if (!copy_destination_resource && !copy_source_resource) {{
            ctx->fault_address = copy_destination;
            ctx->fault_bytes = copy_count;
            return BAD_MEMORY;
        }}
        __asm__ __volatile__("rep movsb"
                             : "+c"(copy_count), "+D"(copy_destination),
                               "+S"(copy_source)
                             : : "memory");
        if (store(ctx, r[1], 0, copy_count, 8) ||
            store(ctx, r[1], 8, copy_destination, 8) ||
            store(ctx, r[1], 16, copy_source, 8) ||
            store(ctx, r[1], 24, r[5], 8))
            return BAD_MEMORY;
        r[0] = r[1];
    }} else if (portal->abi == PORTAL_ABI_STACK_PASSTHROUGH_UNARY_CALL) {{
        if (native_executable(ctx, portal->semantic_target0) ||
            (portal->semantic_target1 != 4 && portal->semantic_target1 != 8) ||
            r[3] != r[10] ||
            !resolve(ctx, r[1], 16, RIGHT_R | RIGHT_W, RESOURCE_STACK))
            return BAD_PORTAL;
        invoke_unary = (native_unary_portal_fn)(unsigned long)
            portal->semantic_target0;
        /* The descriptor binds the old-instruction call and an RSP
         * input/output pair.  Hardware RSP belongs to this root executor;
         * canonical BPF's RSP is copied through the aggregate as data. */
        __asm__ __volatile__("" ::: "memory");
        value = invoke_unary(r[2]);
        __asm__ __volatile__("" ::: "memory");
        if (store(ctx, r[1], 0, value, (u32)portal->semantic_target1) ||
            store(ctx, r[1], 8, r[3], 8))
            return BAD_MEMORY;
        r[0] = 0;
    }} else if (portal->abi == PORTAL_ABI_PAGE_CLEAR) {{
        if (portal->semantic_target0 || portal->semantic_target1 ||
            r[2] != 0 || r[3] != 4096 || r[5] != r[10] ||
            r[4] + 4096 < r[4] ||
            !resolve(ctx, r[1], 24, RIGHT_R | RIGHT_W, RESOURCE_STACK))
            return BAD_PORTAL;
        clear_destination = resolve(
            ctx, r[4], 4096, RIGHT_R | RIGHT_W, RESOURCE_ANY);
        if (!clear_destination) return BAD_MEMORY;
        copy_count = 4096 / sizeof(u64);
        /* The admitted descriptor's alternative instruction is exactly
         * "shrq $3; rep stosq".  Execute that hash-bound, policy-free
         * machine effect after checking authority for the complete page. */
        __asm__ __volatile__("rep stosq"
                             : "+D"(clear_destination), "+c"(copy_count)
                             : "a"(0ULL) : "memory");
        if (store(ctx, r[1], 0, 0, 8) ||
            store(ctx, r[1], 8, r[4] + 4096, 8) ||
            store(ctx, r[1], 16, r[5], 8))
            return BAD_MEMORY;
        r[0] = 0;
    }} else if (portal->abi == PORTAL_ABI_USER_CLEAR) {{
        if (portal->semantic_target0 || portal->semantic_target1 ||
            r[2] != 0 || r[3] > 4096 || r[5] != r[10] ||
            r[4] >= 0x0000800000000000ULL ||
            r[3] > 0x0000800000000000ULL - r[4] ||
            !resolve(ctx, r[1], 24, RIGHT_R | RIGHT_W, RESOURCE_STACK))
            return BAD_PORTAL;
        /* Tail-enter the exact hash-bound KOperation with its original
         * exception-table PC while retaining the executor's real CPU stack.
         * The leaf writes remaining-count/destination into the BPF aggregate;
         * only its machine-RSP result is translated back to logical BPF RSP. */
        __asm__ __volatile__("" ::: "memory");
        __ebpfos_successor_user_clear_tail(
            portal->target, r[1], r[2], r[3], r[4]);
        __asm__ __volatile__("" ::: "memory");
        if (store(ctx, r[1], 16, r[5], 8))
            return BAD_MEMORY;
        r[0] = 0;
    }} else if (portal->abi == PORTAL_ABI_STACK_CALL) {{
        if (portal->semantic_target0 || portal->semantic_target1)
            return BAD_PORTAL;
        /* The verified KOperation's native encoding changes hardware RSP.
         * Decode its one bound call target, then execute that canonical BPF
         * component on the successor's logical stack instead. */
        encoding = resolve(ctx, portal->target, 12, RIGHT_R | RIGHT_X,
                           RESOURCE_NATIVE_CODE);
        if (!encoding || encoding[0] != 0x48 || encoding[1] != 0x89 ||
            encoding[2] != 0xfc || encoding[3] != 0xe8 ||
            encoding[8] != 0x48 || encoding[9] != 0x89 ||
            encoding[10] != 0xe0 || encoding[11] != 0xc3)
            return BAD_PORTAL;
        relative = (s64)(int)get32(encoding + 4);
        target = portal->target + 8;
        if ((relative < 0 && (u64)(-relative) > target) ||
            (relative >= 0 && target + (u64)relative < target))
            return BAD_PORTAL;
        target += relative;
        encoding = resolve(ctx, target, 37, RIGHT_R | RIGHT_X,
                           RESOURCE_NATIVE_CODE);
        if (!encoding ||
            encoding[0] != 0x55 || encoding[1] != 0x48 ||
            encoding[2] != 0x89 || encoding[3] != 0xe5 ||
            encoding[4] != 0x57 || encoding[5] != 0x56 ||
            encoding[6] != 0x52 || encoding[7] != 0x51 ||
            encoding[8] != 0x50 || encoding[9] != 0x41 ||
            encoding[10] != 0x50 || encoding[11] != 0x41 ||
            encoding[12] != 0x51 || encoding[13] != 0x41 ||
            encoding[14] != 0x52 || encoding[15] != 0x41 ||
            encoding[16] != 0x53 || encoding[17] != 0xe8 ||
            encoding[22] != 0x41 || encoding[23] != 0x5b ||
            encoding[24] != 0x41 || encoding[25] != 0x5a ||
            encoding[26] != 0x41 || encoding[27] != 0x59 ||
            encoding[28] != 0x41 || encoding[29] != 0x58 ||
            encoding[30] != 0x58 || encoding[31] != 0x59 ||
            encoding[32] != 0x5a || encoding[33] != 0x5e ||
            encoding[34] != 0x5f || encoding[35] != 0x5d ||
            encoding[36] != 0xc3)
            return BAD_PORTAL;
        relative = (s64)(int)get32(encoding + 18);
        if ((relative < 0 && (u64)(-relative) > target + 22) ||
            (relative >= 0 && target + 22 + (u64)relative < target + 22))
            return BAD_PORTAL;
        target += 22 + relative;
        encoding = resolve(ctx, target, 7, RIGHT_R | RIGHT_X,
                           RESOURCE_NATIVE_CODE);
        if (!encoding || encoding[0] != 0x0f || encoding[1] != 0x0b ||
            encoding[6] != 0xc3)
            return BAD_PORTAL;
        nested_index = get32(encoding + 2);
        if (nested_index >= ctx->portal_count) return BAD_PORTAL;
        nested_portal = &ctx->portals[nested_index];
        if (nested_portal->index != nested_index ||
            nested_portal->direction != PORTAL_NATIVE_TO_BPF ||
            nested_portal->abi != PORTAL_ABI_DIRECT ||
            nested_portal->semantic_target0 ||
            nested_portal->semantic_target1 ||
            indexed_executable(ctx, nested_portal->target,
                               RESOURCE_BPF_CODE,
                               nested_portal->target_resource_index))
            return BAD_PORTAL;
        stack_pointer = r[1];
        status = run(ctx, nested_portal->target, &nested_invocation, 1,
                     (struct ebpfos_successor_machine *)0);
        if (status) return status;
        r[0] = stack_pointer;
    }} else if (portal->abi == PORTAL_ABI_IRQ_STACK_CALL) {{
        /* The typed frame is the complete verifier-visible semantics for the
         * generated hardirq stack leaf.  Keep hardware RSP in this universal
         * executor and run enter/callback/exit as canonical BPF instead. */
        if (bpf_executable(ctx, portal->semantic_target0) ||
            bpf_executable(ctx, portal->semantic_target1) ||
            load(ctx, r[1], 16, &callback, 8) ||
            load(ctx, r[1], 24, &irq_stack, 8) ||
            load(ctx, r[1], 32, &pt_regs, 8) ||
            load(ctx, r[1], 40, &duplicate_irq_stack, 8) ||
            load(ctx, r[1], 48, &saved_stack, 8))
            return BAD_MEMORY;
        if (bpf_executable(ctx, callback) || irq_stack < 8 ||
            duplicate_irq_stack != irq_stack || saved_stack != r[10] ||
            !resolve(ctx, irq_stack - 8, 8, RIGHT_R | RIGHT_W,
                     RESOURCE_ANY) ||
            !resolve(ctx, pt_regs, 8, RIGHT_R, RESOURCE_ANY))
            return BAD_PORTAL;
        status = run(ctx, portal->semantic_target0, &nested_invocation, 1,
                     (struct ebpfos_successor_machine *)0);
        if (status) return status;
        nested_invocation.arguments[0] = pt_regs;
        nested_invocation.arguments[1] = 0;
        nested_invocation.arguments[2] = 0;
        nested_invocation.arguments[3] = 0;
        nested_invocation.arguments[4] = 0;
        nested_invocation.value = 0;
        status = run(ctx, callback, &nested_invocation, 1,
                     (struct ebpfos_successor_machine *)0);
        if (status) return status;
        nested_invocation.arguments[0] = 0;
        nested_invocation.value = 0;
        status = run(ctx, portal->semantic_target1, &nested_invocation, 1,
                     (struct ebpfos_successor_machine *)0);
        if (status) return status;
        if (store(ctx, r[1], 0, 0, 8) ||
            store(ctx, r[1], 8, saved_stack, 8))
            return BAD_MEMORY;
        r[0] = 0;
    }} else {{
        return BAD_PORTAL;
    }}
    ++ctx->portal_invocations;
    ctx->last_portal = index;
    ctx->last_portal_identity_low = portal->descriptor_identity_low;
    return OK;
}}

static int invoke_portal(struct ebpfos_successor_context *ctx, u64 r[11],
                         u32 index)
{{
    struct ebpfos_successor_portal *portal;
    native_portal_fn invoke;
    u8 *percpu_source;
    u64 address;
    if (index >= ctx->portal_count) return BAD_PORTAL;
    portal = &ctx->portals[index];
    if (portal->index != index || portal->direction != PORTAL_BPF_TO_NATIVE ||
        indexed_executable(ctx, portal->target, RESOURCE_NATIVE_CODE,
                           portal->target_resource_index))
        return BAD_PORTAL;
    if (portal->abi == PORTAL_ABI_DYNAMIC_GS_LOAD64 ||
        portal->abi == PORTAL_ABI_DYNAMIC_GS_STORE) {{
        if (portal->semantic_target0 ||
            (portal->semantic_target1 != 1 && portal->semantic_target1 != 2 &&
             portal->semantic_target1 != 4 && portal->semantic_target1 != 8))
            return BAD_PORTAL;
        if (percpu_gs_address(ctx, r[1], portal->semantic_target1, &address)) {{
            ctx->fault_address = r[1];
            ctx->fault_bytes = portal->semantic_target1;
            return BAD_MEMORY;
        }}
        if (portal->abi == PORTAL_ABI_DYNAMIC_GS_LOAD64) {{
            if (ctx->fuel <= __ebpfos_successor_component_probe_fuel) {{
                /* The bounded probe's provenance counters intentionally
                 * measure canonical BPF accesses, not its GS KOperations. */
                percpu_source = resolve(
                    ctx, address, portal->semantic_target1,
                    RIGHT_R, RESOURCE_ANY);
                if (!percpu_source || read_scalar(
                        percpu_source, (u32)portal->semantic_target1,
                        &r[0])) {{
                    ctx->fault_address = address;
                    ctx->fault_bytes = portal->semantic_target1;
                    return BAD_MEMORY;
                }}
            }} else if (load(ctx, address, 0, &r[0],
                             (u32)portal->semantic_target1)) {{
                return BAD_MEMORY;
            }}
        }} else {{
            if (store(ctx, address, 0, r[2],
                      (u32)portal->semantic_target1))
                return BAD_MEMORY;
            r[0] = 0;
        }}
        ++ctx->portal_invocations;
        ctx->last_portal = index;
        ctx->last_portal_identity_low = portal->descriptor_identity_low;
        return OK;
    }}
    if (portal->abi != PORTAL_ABI_DIRECT)
        return invoke_portal_slow(ctx, r, index);
    if (portal->semantic_target0 || portal->semantic_target1)
        return BAD_PORTAL;
    invoke = (native_portal_fn)(unsigned long)portal->target;
    /* Keep direct KOperations out of the multi-ABI slow function while
     * retaining its exact descriptor/resource admission and compiler memory
     * boundary.  No portal index or KOperation semantic is special-cased. */
    __asm__ __volatile__("" ::: "memory");
    r[0] = invoke(r[1], r[2], r[3], r[4], r[5]);
    __asm__ __volatile__("" ::: "memory");
    ++ctx->portal_invocations;
    ctx->last_portal = index;
    ctx->last_portal_identity_low = portal->descriptor_identity_low;
    return OK;
}}

static int accelerate_portal_trampoline(
        struct ebpfos_successor_context *ctx, u64 r[11], u64 target,
        u64 *pc)
{{
    u64 resource_index = ctx->portal_trampoline_resource_index;
    u64 saved_stack_pointer;
    u64 runtime_base = __ebpfos_successor_runtime_virtual_base +
                       BPF_PORTAL_TRAMPOLINE_RUNTIME_OFFSET;
    u64 relative;
    u32 index, argument;
    int status;
    /* Generated BPF-to-native portals are exactly one admitted portal call
     * followed by exit.  Fuse that verifier-visible trampoline without
     * allocating or clearing a frame it provably never reads.  The temporary
     * depth and R10 are still identical to a normal BPF call, and the portal
     * performs the same current-epoch descriptor and native-code checks. */
    if (!BPF_PORTAL_TRAMPOLINE_COUNT || target < runtime_base)
        return NOT_PORTAL;
    relative = target - runtime_base;
    if ((relative & 15) ||
        relative / 16 >= BPF_PORTAL_TRAMPOLINE_COUNT ||
        !resolve_cached(ctx, target, 16, RIGHT_R | RIGHT_X,
                        RESOURCE_BPF_CODE, &resource_index))
        return NOT_PORTAL;
    index = successor_bpf_portal_indices[relative / 16];
    if (ctx->depth >= MAX_CALL_DEPTH ||
        (u64)(ctx->depth + 2) * STACK_FRAME_BYTES > ctx->stack_bytes)
        return BAD_CALL;
    ctx->portal_trampoline_resource_index = resource_index;
    saved_stack_pointer = r[10];
    ++ctx->depth;
    r[10] = ctx->stack_virtual_start +
            (u64)(ctx->depth + 1) * STACK_FRAME_BYTES;
    status = invoke_portal(ctx, r, index);
    --ctx->depth;
    r[10] = saved_stack_pointer;
    if (status) return status;
    for (argument = 1; argument <= 5; ++argument) r[argument] = 0;
    *pc += 8;
    return OK;
}}

static int call_instruction(struct ebpfos_successor_context *ctx, u64 r[11],
                            u64 *pc, u8 source, int immediate)
{{
    u64 target;
    int status;
    if (source == 15) {{
        if (immediate < 0) return BAD_PORTAL;
        status = invoke_portal(ctx, r, (u32)immediate);
        if (!status) *pc += 8;
        return status;
    }}
    if (source != 1) return BAD_CALL;
    target = *pc + 8 + (s64)immediate * 8;
    if (ctx->fuel > __ebpfos_successor_component_probe_fuel) {{
        status = accelerate_portal_trampoline(ctx, r, target, pc);
        if (status != NOT_PORTAL) return status;
    }}
    if (target == __ebpfos_successor_memcpy_component &&
        __ebpfos_successor_memcpy_component_identity_low ==
            MEMCPY_ACCELERATOR_IDENTITY_LOW &&
        accelerate_memcpy(ctx, r[1], r[2], r[3])) {{
        r[0] = 0;
        *pc += 8;
        return OK;
    }}
    if (target == __ebpfos_successor_memset_component &&
        __ebpfos_successor_memset_component_identity_low ==
            MEMSET_ACCELERATOR_IDENTITY_LOW &&
        accelerate_memset(ctx, r[1], (u8)r[2], r[3])) {{
        r[0] = 0;
        *pc += 8;
        return OK;
    }}
    return enter(ctx, r, pc, target);
}}

static __attribute__((always_inline)) inline int accelerate_verified_block(
        u64 r[11], u64 *pc_address, u64 *fuel_address,
        u64 *fault_pc_address, u64 fetch_virtual_start,
        u64 fetch_virtual_end, u8 *fetch_host_start, u8 code,
        u8 registers, short off, int imm)
{{
    u64 pc = *pc_address, fuel = *fuel_address, raw, instruction_pc;
    u8 dst, src;
    int accelerated = 0;
    for (;;) {{
        dst = registers & 15;
        src = registers >> 4;
        if (!fuel) break;
        --fuel;
        instruction_pc = pc;
        switch (code) {{
{block_emitted}
        default:
            ++fuel;
            goto done;
        }}
        accelerated = 1;
        *fault_pc_address = instruction_pc;
        if (!fuel || pc < fetch_virtual_start ||
            pc > fetch_virtual_end - 8)
            break;
        raw = get64(fetch_host_start + (pc - fetch_virtual_start));
        code = (u8)raw;
        registers = (u8)(raw >> 8);
        off = (short)(raw >> 16);
        imm = (int)(raw >> 32);
    }}
done:
    *pc_address = pc;
    *fuel_address = fuel;
    return accelerated;
}}

static int successor_enable_interrupts(struct ebpfos_successor_context *ctx)
{{
    u64 registers[11] = {{ 0 }};
    struct ebpfos_successor_portal *portal;
    if (!ctx || INTERRUPT_ENABLE_PORTAL >= ctx->portal_count)
        return BAD_PORTAL;
    portal = &ctx->portals[INTERRUPT_ENABLE_PORTAL];
    if (portal->descriptor_identity_low != INTERRUPT_ENABLE_IDENTITY_LOW ||
        portal->abi != PORTAL_ABI_DIRECT || portal->semantic_target0 ||
        portal->semantic_target1)
        return BAD_PORTAL;
    return invoke_portal(ctx, registers, INTERRUPT_ENABLE_PORTAL);
}}

static int run(struct ebpfos_successor_context *ctx, u64 entry,
               struct ebpfos_successor_invocation *out, u32 nested,
               struct ebpfos_successor_machine *machine)
{{
    u64 r[11] = {{0}};
    u64 pc = entry, fault_pc = entry, value = 0;
    u64 fuel_start, fuel;
    u64 fetch_virtual_start = 0, fetch_virtual_end = 0;
    u8 *fetch_host_start = (u8 *)0;
    u8 instruction[8], next[8];
    u32 i, base_depth, saved_depth, resuming;
    int status;
    resuming = machine && machine->valid;
    if (!ctx || !out || (!nested && ctx->active) || (resuming && nested) ||
        ctx->active >= MAX_CALL_DEPTH || !ctx->resources || !ctx->portals ||
        ctx->runtime_authority_profile != 0x{authority_tag:016x}ULL ||
        !ctx->fuel || ctx->fuel > MAX_EXECUTOR_STEPS ||
        (u64)(ctx->depth + 1 + (nested != 0)) * STACK_FRAME_BYTES >
            ctx->stack_bytes ||
        !resolve(ctx, ctx->stack_virtual_start, ctx->stack_bytes,
                 RIGHT_R | RIGHT_W, RESOURCE_STACK)) return BAD_ARGUMENT;
    if (resuming) {{
        if (machine->reserved || machine->base_depth > ctx->depth ||
            machine->saved_depth > machine->base_depth ||
            bpf_executable(ctx, machine->pc))
            return BAD_ARGUMENT;
        for (i = 0; i != 11; ++i) r[i] = machine->registers[i];
        pc = machine->pc;
        base_depth = machine->base_depth;
        saved_depth = machine->saved_depth;
    }} else {{
        saved_depth = ctx->depth;
        if (nested) ++ctx->depth;
        base_depth = ctx->depth;
        if (clear_stack_frame(ctx, base_depth, STACK_FRAME_BYTES)) {{
            ctx->depth = saved_depth;
            return BAD_MEMORY;
        }}
        for (i = 0; i != 5; ++i) r[i + 1] = out->arguments[i];
        r[10] = ctx->stack_virtual_start +
                (u64)(base_depth + 1) * STACK_FRAME_BYTES;
    }}
    fuel_start = ctx->fuel;
    fuel = fuel_start;
    /* The executor owns fuel while this invocation is active.  Publish it at
     * portal/recursive boundaries and on exit instead of writing shared
     * context state for every canonical instruction.  Probe provenance only
     * tests whether the invocation started inside its bounded fuel window. */
    ++ctx->active;
    while (fuel) {{
        u8 code, registers, dst, src;
        short off;
        int imm;
        fault_pc = pc;
        if (!fetch_host_start || pc < fetch_virtual_start ||
            pc > fetch_virtual_end - 8) {{
            struct ebpfos_successor_resource *fetch_resource;
            if (fetch(ctx, pc, instruction)) {{
                ctx->fault_address = pc;
                ctx->fault_bytes = 8;
                status = BAD_EXEC;
                goto done;
            }}
            fetch_resource = &ctx->resources[ctx->fetch_resource_index];
            if (fetch_resource->bytes < 8 ||
                fetch_resource->virtual_start + fetch_resource->bytes <
                    fetch_resource->virtual_start) {{
                ctx->fault_address = 0;
                ctx->fault_bytes = 0;
                status = BAD_EXEC;
                goto done;
            }}
            fetch_virtual_start = fetch_resource->virtual_start;
            fetch_virtual_end = fetch_virtual_start + fetch_resource->bytes;
            fetch_host_start = fetch_resource->host_start;
        }} else {{
            put64(instruction, get64(fetch_host_start +
                (pc - fetch_virtual_start)));
        }}
        code = instruction[0]; registers = instruction[1];
        dst = registers & 15; src = registers >> 4;
        off = (short)get16(instruction + 2); imm = (int)get32(instruction + 4);
        /* The current-epoch executable resource is immutable and was
         * successor-reverified before publication.  Its register operands,
         * including the read-only R10 rule, therefore need no duplicate
         * admission branch in this policy-free execution loop. */
        if (accelerate_verified_block(
                r, &pc, &fuel, &fault_pc, fetch_virtual_start,
                fetch_virtual_end, fetch_host_start, code, registers,
                off, imm))
            continue;
        --fuel;
#define FAIL(error) do {{ status = (error); goto done; }} while (0)
        switch (code) {{
{emitted}
        default: status = BAD_OPCODE; goto done;
        }}
#undef FAIL
    }}
    status = OUT_OF_FUEL;
done:
    ctx->fuel = fuel;
    ctx->executed_steps += fuel_start - fuel;
    ctx->fault_pc = fault_pc;
    if (status != BAD_MEMORY && status != BAD_EXEC) {{
        ctx->fault_address = 0;
        ctx->fault_bytes = 0;
    }}
    if (machine && status == OUT_OF_FUEL) {{
        for (i = 0; i != 11; ++i) machine->registers[i] = r[i];
        machine->pc = pc;
        machine->base_depth = base_depth;
        machine->saved_depth = saved_depth;
        machine->valid = 1;
        machine->reserved = 0;
    }} else {{
        if (machine) machine->valid = 0;
        ctx->depth = saved_depth;
    }}
    --ctx->active;
    return status;
}}

__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_context_pointer;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_runtime_virtual_base;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_ud_fallback_pointer;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_cpu_entry_target;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_cpu_contexts[4];
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_cpu_portal_contexts[4];
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_cpu_transaction_contexts[4];
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_cpu_stack_lows[4];
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_cpu_stack_highs[4];
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_cpu_ist_stack_lows[4][7];
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_cpu_ist_stack_highs[4][7];
__attribute__((section(".data.successor.executor"), used))
struct ebpfos_successor_machine __ebpfos_successor_cpu_machines[4];
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_verifier_entry;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_verifier_jobs;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_verifier_job_count;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_fuel;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_cpu_entry_argument;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_data_loads;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_data_stores;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_portal;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_descriptor_identity_low;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_idle_portal;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_idle_descriptor_identity_low;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_store_address;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_store_resource_index;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_store_bytes;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_store_or_mask;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_memset_component;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_memset_component_identity_low;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_memcpy_component;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_memcpy_component_identity_low;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_transaction_state_pointer;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_transaction_source_target;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_transaction_replacement_target;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_transaction_source_digest[4];
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_transaction_replacement_digest[4];
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_application_state_pointer;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_application_kernel_gs_base;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_task_pid_address;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_task_tgid_address;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_jit_program_count;
__attribute__((section(".data.successor.executor"), used))
struct ebpfos_successor_jit_program __ebpfos_successor_jit_programs[64];
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_pid_number_address;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_launch_entry;
__attribute__((section(".data.successor.executor"), used))
volatile u64 __ebpfos_successor_launch_state;
__attribute__((section(".data.successor.executor"), used))
volatile s64 __ebpfos_successor_launch_result;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_exec_pt_regs;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_exec_application_state_pointer;
__attribute__((section(".data.successor.executor"), used))
struct ebpfos_successor_application_state
    __ebpfos_successor_exec_application_state;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_cpu_cr4_shadow_addresses[4];
__attribute__((section(".data.successor.executor"), used))
volatile u64 __ebpfos_successor_publication_cpu_flags[4];
__attribute__((section(".data.successor.executor"), used))
volatile s64 __ebpfos_successor_publication_cpu_failures[4];

__asm__(
".pushsection .text.successor.root,\\042ax\\042,@progbits\\n"
".balign 16\\n"
".globl __ebpfos_successor_user_clear_tail\\n"
".type __ebpfos_successor_user_clear_tail,@function\\n"
"__ebpfos_successor_user_clear_tail:\\n"
"movq %rdi, %r11\\n"
"movq %rsi, %rdi\\n"
"movq %rdx, %rsi\\n"
"movq %rcx, %rdx\\n"
"movq %r8, %rcx\\n"
"movq %rsp, %r8\\n"
"jmpq *%r11\\n"
".size __ebpfos_successor_user_clear_tail, .-__ebpfos_successor_user_clear_tail\\n"
".balign 16\\n"
".globl __ebpfos_successor_ud_root_entry\\n"
".type __ebpfos_successor_ud_root_entry,@function\\n"
"__ebpfos_successor_ud_root_entry:\\n"
"cld\\n"
"pushq %r9\\n"
"pushq %r8\\n"
"pushq %rcx\\n"
"pushq %rdx\\n"
"pushq %rsi\\n"
"pushq %rdi\\n"
"pushq %rax\\n"
"xorq %rdi, %rdi\\n"
"movq %rsp, %rsi\\n"
"call __ebpfos_successor_native_portal_trap\\n"
"testl %eax, %eax\\n"
"jne 1f\\n"
"popq %rax\\n"
"popq %rdi\\n"
"popq %rsi\\n"
"popq %rdx\\n"
"popq %rcx\\n"
"popq %r8\\n"
"popq %r9\\n"
"iretq\\n"
"1:\\n"
"cmpl $-9, %eax\\n"
"je 2f\\n"
"cmpl $-8, %eax\\n"
"je 4f\\n"
"movq %rsp, %rdi\\n"
"movl %eax, %esi\\n"
"xorq %rdx, %rdx\\n"
"call __ebpfos_successor_record_native_portal_failure\\n"
"cli\\n"
"3: hlt\\n"
"jmp 3b\\n"
"4:\\n"
"movq %rsp, %rdi\\n"
"movl %eax, %esi\\n"
"xorq %rdx, %rdx\\n"
"call __ebpfos_successor_record_native_portal_failure\\n"
"cli\\n"
"5: hlt\\n"
"jmp 5b\\n"
"2:\\n"
"popq %rax\\n"
"popq %rdi\\n"
"popq %rsi\\n"
"popq %rdx\\n"
"popq %rcx\\n"
"popq %r8\\n"
"popq %r9\\n"
"jmpq *__ebpfos_successor_ud_fallback_pointer(%rip)\\n"
".size __ebpfos_successor_ud_root_entry, .-__ebpfos_successor_ud_root_entry\\n"
".balign 16\\n"
".globl __ebpfos_successor_cpu_root_entry\\n"
".type __ebpfos_successor_cpu_root_entry,@function\\n"
"__ebpfos_successor_cpu_root_entry:\\n"
"cld\\n"
"subq $64, %rsp\\n"
"movq %rdi, 16(%rsp)\\n"
"movq %rsp, %rdi\\n"
"call context_for_stack\\n"
"testq %rax, %rax\\n"
"jz 9f\\n"
"movq %rax, %rdi\\n"
"movq 128(%rdi), %r9\\n"
"movw %r9w, 0(%rsp)\\n"
"movq 112(%rdi), %r8\\n"
"movq %r8, 2(%rsp)\\n"
"lgdtq 0(%rsp)\\n"
"movq 136(%rdi), %rax\\n"
"ltr %ax\\n"
"movq 104(%rdi), %r8\\n"
"movl $0xc0000101, %ecx\\n"
"movl %r8d, %eax\\n"
"shrq $32, %r8\\n"
"movl %r8d, %edx\\n"
"wrmsr\\n"
"movq 16(%rsp), %rdi\\n"
"leaq __ebpfos_successor_cpu_cr4_shadow_addresses(%rip), %r9\\n"
"movq (%r9,%rdi,8), %r9\\n"
"testq %r9, %r9\\n"
"jz 9f\\n"
"movq %cr4, %r8\\n"
"movq %r8, (%r9)\\n"
"call __ebpfos_successor_cpu_component_executor\\n"
"movslq %eax, %rax\\n"
"movq 16(%rsp), %rdi\\n"
"leaq __ebpfos_successor_publication_cpu_failures(%rip), %rdx\\n"
"movq %rax, (%rdx,%rdi,8)\\n"
"addq $64, %rsp\\n"
"9: hlt\\n"
"jmp 9b\\n"
".size __ebpfos_successor_cpu_root_entry, .-__ebpfos_successor_cpu_root_entry\\n"
".balign 16\\n"
".globl __ebpfos_successor_application_resume\\n"
".type __ebpfos_successor_application_resume,@function\\n"
"__ebpfos_successor_application_resume:\\n"
"cli\\n"
"movq %rdi, %r10\\n"
"movq __ebpfos_successor_application_kernel_gs_base(%rip), %r8\\n"
"movl $0xc0000101, %ecx\\n"
"movl %r8d, %eax\\n"
"shrq $32, %r8\\n"
"movl %r8d, %edx\\n"
"wrmsr\\n"
"movq 248(%r10), %r8\\n"
"movl $0xc0000100, %ecx\\n"
"movl %r8d, %eax\\n"
"shrq $32, %r8\\n"
"movl %r8d, %edx\\n"
"wrmsr\\n"
"movq 256(%r10), %r8\\n"
"movl $0xc0000102, %ecx\\n"
"movl %r8d, %eax\\n"
"shrq $32, %r8\\n"
"movl %r8d, %edx\\n"
"wrmsr\\n"
"movq %r10, %rax\\n"
"pushq 200(%rax)\\n"
"pushq 56(%rax)\\n"
"pushq 64(%rax)\\n"
"pushq 192(%rax)\\n"
"pushq 48(%rax)\\n"
"movq 80(%rax), %rbx\\n"
"movq 88(%rax), %rcx\\n"
"movq 96(%rax), %rdx\\n"
"movq 104(%rax), %rsi\\n"
"movq 120(%rax), %rbp\\n"
"movq 128(%rax), %r8\\n"
"movq 136(%rax), %r9\\n"
"movq 144(%rax), %r10\\n"
"movq 152(%rax), %r11\\n"
"movq 160(%rax), %r12\\n"
"movq 168(%rax), %r13\\n"
"movq 176(%rax), %r14\\n"
"movq 184(%rax), %r15\\n"
"movq 112(%rax), %rdi\\n"
"movq 72(%rax), %rax\\n"
"swapgs\\n"
"iretq\\n"
".size __ebpfos_successor_application_resume, .-__ebpfos_successor_application_resume\\n"
".popsection\\n");

/* This one-page bridge is emitted from the same authenticated semantic unit as
 * the universal executor.  The donor may execute its direct-map alias before
 * handoff; the successor maps the same physical page at the same alias. */
__asm__(
".pushsection .text.successor.handoff,\\042ax\\042,@progbits\\n"
".balign 16\\n"
".globl __ebpfos_successor_handoff_preflight\\n"
".type __ebpfos_successor_handoff_preflight,@function\\n"
"__ebpfos_successor_handoff_preflight:\\n"
"movq %rsp, %r10\\n"
"movq %cr3, %r11\\n"
"movq %rsi, %cr3\\n"
"movq %rdx, %rsp\\n"
"subq $128, %rsp\\n"
"sidtq 0(%rsp)\\n"
"movw $4095, 16(%rsp)\\n"
"movq %rcx, 18(%rsp)\\n"
"movq %r8, 32(%rsp)\\n"
"movq %rdx, 40(%rsp)\\n"
"movq %r10, 56(%rsp)\\n"
"movq %r11, 64(%rsp)\\n"
"movq %r9, 72(%rsp)\\n"
"movq %rdi, 80(%rsp)\\n"
"movl $0xc0000082, %ecx\\n"
"rdmsr\\n"
"movl %eax, 48(%rsp)\\n"
"movl %edx, 52(%rsp)\\n"
"lidtq 16(%rsp)\\n"
"movq 32(%rsp), %r9\\n"
"movl %r9d, %eax\\n"
"shrq $32, %r9\\n"
"movl %r9d, %edx\\n"
"wrmsr\\n"
"movq %cr3, %rax\\n"
"cmpq %rsi, %rax\\n"
"jne 1f\\n"
"sidtq 88(%rsp)\\n"
"cmpw $4095, 88(%rsp)\\n"
"jne 1f\\n"
"movq 18(%rsp), %r9\\n"
"cmpq %r9, 90(%rsp)\\n"
"jne 1f\\n"
"rdmsr\\n"
"shlq $32, %rdx\\n"
"orq %rdx, %rax\\n"
"cmpq 32(%rsp), %rax\\n"
"jne 1f\\n"
"leaq 80(%rsp), %rax\\n"
"addq $48, %rax\\n"
"cmpq 40(%rsp), %rax\\n"
"jne 1f\\n"
"movq 80(%rsp), %rdi\\n"
"callq *72(%rsp)\\n"
"cmpl $-8, %eax\\n"
"je 3f\\n"
"movslq %eax, %r9\\n"
"jmp 2f\\n"
"3:\\n"
"movabsq $0x45425046484f4631, %r9\\n"
"xorq 80(%rsp), %r9\\n"
"jmp 2f\\n"
"1: xorq %r9, %r9\\n"
"2: movl 48(%rsp), %eax\\n"
"movl 52(%rsp), %edx\\n"
"movl $0xc0000082, %ecx\\n"
"wrmsr\\n"
"lidtq 0(%rsp)\\n"
"movq 64(%rsp), %r11\\n"
"movq 56(%rsp), %r10\\n"
"movq %r11, %cr3\\n"
"movq %r10, %rsp\\n"
"movq %r9, %rax\\n"
"retq\\n"
".size __ebpfos_successor_handoff_preflight, .-__ebpfos_successor_handoff_preflight\\n"
".balign 16\\n"
".globl __ebpfos_successor_handoff_publish\\n"
".type __ebpfos_successor_handoff_publish,@function\\n"
"__ebpfos_successor_handoff_publish:\\n"
"cli\\n"
"movq %rsi, %cr3\\n"
"movq %rdx, %rsp\\n"
"subq $32, %rsp\\n"
"movw $4095, 0(%rsp)\\n"
"movq %rcx, 2(%rsp)\\n"
"lidtq 0(%rsp)\\n"
"addq $32, %rsp\\n"
"movl $0xc0000082, %ecx\\n"
"movl %r8d, %eax\\n"
"shrq $32, %r8\\n"
"movl %r8d, %edx\\n"
"wrmsr\\n"
"leaq __ebpfos_successor_publication_cpu_flags(%rip), %rax\\n"
"movq $1, (%rax,%rdi,8)\\n"
"jmpq *%r9\\n"
".size __ebpfos_successor_handoff_publish, .-__ebpfos_successor_handoff_publish\\n"
".popsection\\n");

__attribute__((section(".text.successor.executor"), used))
int __ebpfos_successor_root_executor(struct ebpfos_successor_context *ctx,
                                     u64 entry,
                                     struct ebpfos_successor_invocation *out)
{{ return run(ctx, entry, out, 0, (struct ebpfos_successor_machine *)0); }}

static int successor_reverify(struct ebpfos_successor_context *ctx)
{{
    struct ebpfos_successor_verifier_job *jobs;
    struct ebpfos_successor_invocation verification = {{ {{0}}, 0 }};
    u64 index;
    int status;
    if (!ctx || !__ebpfos_successor_verifier_job_count)
        return BAD_ARGUMENT;
    jobs = (struct ebpfos_successor_verifier_job *)resolve(
        ctx, __ebpfos_successor_verifier_jobs,
        __ebpfos_successor_verifier_job_count * sizeof(*jobs),
        RIGHT_R, RESOURCE_DATA);
    if (!jobs) return BAD_MEMORY;
    for (index = 0; index < __ebpfos_successor_verifier_job_count; ++index) {{
        ctx->fuel = MAX_EXECUTOR_STEPS;
        verification.arguments[0] =
            __ebpfos_successor_verifier_jobs + index * sizeof(*jobs);
        verification.value = 0;
        status = run(ctx, __ebpfos_successor_verifier_entry,
                     &verification, 0,
                     (struct ebpfos_successor_machine *)0);
        if (status || verification.value) {{
            ctx->fault_pc = __ebpfos_successor_verifier_entry;
            ctx->fault_address = __ebpfos_successor_verifier_jobs +
                index * sizeof(*jobs);
            ctx->fault_bytes = status ? (u64)(s64)status : verification.value;
            return status ? status : BAD_EXEC;
        }}
    }}
    return OK;
}}

static u64 read_gs_base(void)
{{
    u32 low, high;
    __asm__ volatile("rdmsr" : "=a"(low), "=d"(high) : "c"(0xc0000101U));
    return (u64)low | (u64)high << 32;
}}

static void write_gs_base(u64 value)
{{
    u32 low = (u32)value, high = (u32)(value >> 32);
    __asm__ volatile("wrmsr" : : "c"(0xc0000101U), "a"(low), "d"(high)
                     : "memory");
}}

static int transaction_digest_equal(
        volatile u64 left[4], volatile u64 right[4])
{{
    u32 index;
    for (index = 0; index < 4; ++index)
        if (left[index] != right[index]) return 0;
    return 1;
}}

static int transaction_all_acknowledged(
        struct ebpfos_successor_transaction_state *state, u64 epoch)
{{
    u32 cpu;
    for (cpu = 0; cpu < 4; ++cpu)
        if (state->acknowledged_epoch[cpu] != epoch) return 0;
    return 1;
}}

static int transaction_all_called(
        volatile u64 calls[4])
{{
    u32 cpu;
    for (cpu = 0; cpu < 4; ++cpu)
        if (!calls[cpu]) return 0;
    return 1;
}}

static int successor_transaction_step(u64 cpu)
{{
    struct ebpfos_successor_invocation invocation = {{ {{0}}, 0 }};
    struct ebpfos_successor_transaction_state *state;
    struct ebpfos_successor_context *ctx;
    u64 epoch, index, target;
    int status;
    if (cpu >= 4) return BAD_ARGUMENT;
    ctx = (struct ebpfos_successor_context *)(unsigned long)
        __ebpfos_successor_cpu_transaction_contexts[cpu];
    if (!ctx || ctx->active || ctx->depth) return BAD_ARGUMENT;
    state = (struct ebpfos_successor_transaction_state *)resolve(
        ctx, __ebpfos_successor_transaction_state_pointer, sizeof(*state),
        RIGHT_R | RIGHT_W, RESOURCE_ROOT_GRAPH);
    if (!state) return BAD_MEMORY;
    for (index = 0; index < 4; ++index)
        if (__ebpfos_successor_publication_cpu_flags[index] != 2) return OK;
    if (state->magic != TRANSACTION_MAGIC) {{
        if (cpu || state->magic) return OK;
        if (bpf_executable(ctx,
                __ebpfos_successor_transaction_source_target) ||
            bpf_executable(ctx,
                __ebpfos_successor_transaction_replacement_target))
            return BAD_EXEC;
        state->version = TRANSACTION_VERSION;
        state->phase = TRANSACTION_SOURCE;
        state->epoch = 1;
        state->target = __ebpfos_successor_transaction_source_target;
        state->source_target =
            __ebpfos_successor_transaction_source_target;
        state->replacement_target =
            __ebpfos_successor_transaction_replacement_target;
        for (index = 0; index < 4; ++index) {{
            state->source_digest[index] =
                __ebpfos_successor_transaction_source_digest[index];
            state->replacement_digest[index] =
                __ebpfos_successor_transaction_replacement_digest[index];
        }}
        if (transaction_digest_equal(state->source_digest,
                                     state->replacement_digest))
            return BAD_ARGUMENT;
        state->abstract_state = 0x535543434553534fULL;
        state->magic = TRANSACTION_MAGIC;
    }}
    if (state->magic != TRANSACTION_MAGIC ||
        state->version != TRANSACTION_VERSION || state->failure ||
        state->phase < TRANSACTION_SOURCE ||
        state->phase > TRANSACTION_COMPLETE || !state->epoch)
        return BAD_ARGUMENT;
    epoch = state->epoch;
    target = state->target;
    if (bpf_executable(ctx, target)) return BAD_EXEC;
    ctx->fuel = MAX_EXECUTOR_STEPS;
    status = run(ctx, target, &invocation, 0,
                 (struct ebpfos_successor_machine *)0);
    if (status) goto fail;
    if (target == state->source_target)
        ++state->source_calls[cpu];
    else if (target == state->replacement_target)
        ++state->replacement_calls[cpu];
    else {{ status = BAD_EXEC; goto fail; }}
    state->acknowledged_epoch[cpu] = epoch;
    if (cpu || !transaction_all_acknowledged(state, epoch)) return OK;
    if (state->phase == TRANSACTION_SOURCE) {{
        if (epoch != 1 || target != state->source_target ||
            !transaction_all_called(state->source_calls))
            {{ status = BAD_ARGUMENT; goto fail; }}
        state->saved_target = state->target;
        state->saved_abstract_state = state->abstract_state;
        for (index = 0; index < 4; ++index)
            state->saved_digest[index] = state->source_digest[index];
        state->target = state->replacement_target;
        state->phase = TRANSACTION_REPLACEMENT;
        state->epoch = 2;
        state->commits = 1;
    }} else if (state->phase == TRANSACTION_REPLACEMENT) {{
        if (epoch != 2 || target != state->replacement_target ||
            !transaction_all_called(state->replacement_calls))
            {{ status = BAD_ARGUMENT; goto fail; }}
        state->target = state->source_target;
        state->phase = TRANSACTION_ROLLED_BACK;
        state->epoch = 3;
        state->rollbacks = 1;
    }} else if (state->phase == TRANSACTION_ROLLED_BACK) {{
        if (epoch != 3 || target != state->saved_target ||
            !transaction_digest_equal(state->source_digest,
                                      state->saved_digest) ||
            state->abstract_state != state->saved_abstract_state ||
            !transaction_all_called(state->source_calls) ||
            !transaction_all_called(state->replacement_calls))
            {{ status = BAD_ARGUMENT; goto fail; }}
        state->exact_rollback = 1;
        state->phase = TRANSACTION_COMPLETE;
    }}
    return OK;
fail:
    state->failure = (u64)(s64)status;
    return status;
}}

static int successor_all_cpus_published(void)
{{
    u32 cpu;
    for (cpu = 0; cpu < 4; ++cpu)
        if (__ebpfos_successor_publication_cpu_flags[cpu] != 2)
            return 0;
    return 1;
}}

static int successor_application_resume_if_ready(u64 cpu)
{{
    struct ebpfos_successor_application_state *application;
    volatile u32 *task_pid;
    volatile u32 *task_tgid;
    volatile u32 *pid_number;
    if (cpu) return OK;
    if (!successor_all_cpus_published()) return OK;
    application = (struct ebpfos_successor_application_state *)(unsigned long)
        __ebpfos_successor_application_state_pointer;
    if (!application || application->magic != APPLICATION_STATE_MAGIC ||
        application->version != APPLICATION_STATE_VERSION ||
        application->header_bytes != 264 ||
        application->page_record_bytes != 32 ||
        !application->page_count ||
        application->page_count > application->page_capacity ||
        !application->retired ||
        application->donor_pages_poisoned < application->page_count ||
        application->donor_pages_reclaimed < application->page_count ||
        application->donor_pages_poisoned !=
            application->donor_pages_reclaimed ||
        !application->donor_fault_address ||
        !application->user_rip || !application->user_rsp ||
        (application->user_cs & 3) != 3 ||
        (application->user_ss & 3) != 3 || application->resume_state)
        return BAD_ARGUMENT;
    task_pid = (volatile u32 *)(unsigned long)
        __ebpfos_successor_task_pid_address;
    task_tgid = (volatile u32 *)(unsigned long)
        __ebpfos_successor_task_tgid_address;
    pid_number = (volatile u32 *)(unsigned long)
        __ebpfos_successor_pid_number_address;
    if (!application->donor_pid || !application->donor_tgid ||
        !task_pid || !task_tgid || !pid_number)
        return BAD_ARGUMENT;
    *task_pid = application->donor_pid;
    *task_tgid = application->donor_tgid;
    *pid_number = application->donor_pid;
    application->resume_state = APPLICATION_RESUMED;
    __asm__ volatile("" : : : "memory");
    __ebpfos_successor_application_resume(application);
}}

static int successor_launch_if_ready(u64 cpu)
{{
    struct ebpfos_successor_invocation invocation = {{ {{0}}, 0 }};
    struct ebpfos_successor_context *ctx;
    int status;
    if (cpu || !__ebpfos_successor_launch_entry) return OK;
    if (!successor_all_cpus_published()) return OK;
    if (__ebpfos_successor_launch_state) return OK;
    /* The persistent CPU lane retains the compiled idle component's call
     * frames across fuel yields.  Launch is independent orchestration and
     * must use the existing depth-zero transaction lane rather than spend
     * that machine's bounded call-depth budget. */
    ctx = (struct ebpfos_successor_context *)(unsigned long)
        __ebpfos_successor_cpu_transaction_contexts[cpu];
    if (!ctx || ctx->active || ctx->depth) return BAD_ARGUMENT;
    if (bpf_executable(ctx, __ebpfos_successor_launch_entry))
        return BAD_EXEC;
    __ebpfos_successor_launch_state = 1;
    __ebpfos_successor_first_error_pc = 0;
    __ebpfos_successor_first_error_value = 0;
    __ebpfos_successor_error_trace_count = 0;
    __ebpfos_successor_error_trace_active = 1;
    ctx->fuel = MAX_EXECUTOR_STEPS;
    /* The long-lived CPU machine resumes the generated idle component.  A
     * distinct canonical launch must start at its own verified entry rather
     * than accidentally resuming that machine's saved PC/register file. */
    status = run(ctx, __ebpfos_successor_launch_entry, &invocation, 0,
                 (struct ebpfos_successor_machine *)0);
    __ebpfos_successor_error_trace_active = 0;
    __ebpfos_successor_launch_result = status ? (s64)status :
        (s64)invocation.value;
    __ebpfos_successor_launch_state = 2;
    if (status) return status;
    if ((s64)invocation.value) return (int)(s64)invocation.value;
    {{
        struct ebpfos_successor_x86_pt_regs *regs =
            (struct ebpfos_successor_x86_pt_regs *)(unsigned long)
            __ebpfos_successor_exec_pt_regs;
        struct ebpfos_successor_application_state *application =
            (struct ebpfos_successor_application_state *)(unsigned long)
            __ebpfos_successor_exec_application_state_pointer;
        if (!regs || !application || !regs->ip || !regs->sp ||
            regs->ip >= (1ULL << 47) ||
            regs->sp >= (1ULL << 47) || (regs->cs & 3) != 3 ||
            (regs->ss & 3) != 3 || !(regs->flags & 2))
            return BAD_ARGUMENT;
        application->user_rip = regs->ip;
        application->user_rsp = regs->sp;
        application->user_rflags = regs->flags;
        application->user_rax = regs->ax;
        application->user_rbx = regs->bx;
        application->user_rcx = regs->cx;
        application->user_rdx = regs->dx;
        application->user_rsi = regs->si;
        application->user_rdi = regs->di;
        application->user_rbp = regs->bp;
        application->user_r8 = regs->r8;
        application->user_r9 = regs->r9;
        application->user_r10 = regs->r10;
        application->user_r11 = regs->r11;
        application->user_r12 = regs->r12;
        application->user_r13 = regs->r13;
        application->user_r14 = regs->r14;
        application->user_r15 = regs->r15;
        application->user_cs = regs->cs;
        application->user_ss = regs->ss;
        application->user_fs_base = 0;
        application->user_gs_base = 0;
        __asm__ volatile("" : : : "memory");
        __ebpfos_successor_application_resume(application);
    }}
}}

__attribute__((section(".text.successor.executor"), used))
int __ebpfos_successor_cpu_component_probe(u64 cpu)
{{
    struct ebpfos_successor_invocation invocation = {{ {{0}}, 0 }};
    struct ebpfos_successor_context *ctx;
    u64 donor_gs;
    int status;
    if (cpu >= 4) return BAD_ARGUMENT;
    ctx = (struct ebpfos_successor_context *)(unsigned long)
        __ebpfos_successor_cpu_contexts[cpu];
    if (!ctx || ctx->active || ctx->depth) return BAD_ARGUMENT;
    status = successor_reverify(ctx);
    if (status) return status;
    if (!__ebpfos_successor_component_probe_fuel ||
        __ebpfos_successor_component_probe_fuel > MAX_EXECUTOR_STEPS ||
        __ebpfos_successor_component_probe_portal >= ctx->portal_count ||
        __ebpfos_successor_component_probe_idle_portal >= ctx->portal_count ||
        __ebpfos_successor_component_probe_idle_portal ==
            __ebpfos_successor_component_probe_portal ||
        !__ebpfos_successor_component_probe_store_address ||
        __ebpfos_successor_component_probe_store_resource_index >=
            ctx->resource_count ||
        (__ebpfos_successor_component_probe_store_bytes != 1 &&
         __ebpfos_successor_component_probe_store_bytes != 2 &&
         __ebpfos_successor_component_probe_store_bytes != 4 &&
         __ebpfos_successor_component_probe_store_bytes != 8) ||
        !__ebpfos_successor_component_probe_store_or_mask ||
        (__ebpfos_successor_component_probe_store_bytes != 8 &&
         __ebpfos_successor_component_probe_store_or_mask >=
            (1ULL << (8 *
             __ebpfos_successor_component_probe_store_bytes))))
        return BAD_ARGUMENT;
    ctx->executed_steps = 0;
    ctx->portal_invocations = 0;
    ctx->last_portal = (u64)-1;
    ctx->last_portal_identity_low = 0;
    ctx->data_loads = 0;
    ctx->data_stores = 0;
    ctx->last_load_address = 0;
    ctx->last_load_resource_index = (u64)-1;
    ctx->last_load_bytes = 0;
    ctx->last_store_address = 0;
    ctx->last_store_resource_index = (u64)-1;
    ctx->last_store_before = 0;
    ctx->last_store_after = 0;
    ctx->last_store_bytes = 0;
    donor_gs = read_gs_base();
    write_gs_base(ctx->percpu_delta);
    /* The canonical entry declares cpu_startup_entry(enum cpuhp_state), and
     * the compiled body branches on that argument.  Invoke it the way Linux
     * does from the AP bring-up path, with the compiled state constant the
     * generator authenticated, instead of an all-zero invocation. */
    invocation.arguments[0] = __ebpfos_successor_cpu_entry_argument;
    ctx->fuel = __ebpfos_successor_component_probe_fuel;
    status = run(ctx, __ebpfos_successor_cpu_entry_target, &invocation, 0,
                 (struct ebpfos_successor_machine *)0);
    write_gs_base(donor_gs);
    if (status != OUT_OF_FUEL) return status;
    if (ctx->executed_steps != __ebpfos_successor_component_probe_fuel)
        return -20;
    if (ctx->portal_invocations != 2) return -21;
    if (ctx->last_portal != __ebpfos_successor_component_probe_idle_portal)
        return -22;
    if (ctx->last_portal_identity_low !=
        __ebpfos_successor_component_probe_idle_descriptor_identity_low)
        return -23;
    if (ctx->data_loads != __ebpfos_successor_component_probe_data_loads ||
        ctx->data_stores != __ebpfos_successor_component_probe_data_stores)
        return -24;
    if (ctx->last_load_address !=
        __ebpfos_successor_component_probe_store_address) return -25;
    if (ctx->last_store_address !=
        __ebpfos_successor_component_probe_store_address) return -26;
    if (ctx->last_load_resource_index !=
        __ebpfos_successor_component_probe_store_resource_index) return -27;
    if (ctx->last_store_resource_index !=
        __ebpfos_successor_component_probe_store_resource_index) return -28;
    if (ctx->last_load_bytes !=
        __ebpfos_successor_component_probe_store_bytes) return -29;
    if (ctx->last_store_bytes !=
        __ebpfos_successor_component_probe_store_bytes) return -30;
    if (ctx->last_store_after != (ctx->last_store_before |
        __ebpfos_successor_component_probe_store_or_mask)) return -31;
    return OUT_OF_FUEL;
}}

__attribute__((section(".text.successor.executor"), used))
int __ebpfos_successor_cpu_component_executor(u64 cpu)
{{
    struct ebpfos_successor_context *ctx;
    int status;
    if (cpu >= 4) return BAD_ARGUMENT;
    ctx = (struct ebpfos_successor_context *)(unsigned long)
        __ebpfos_successor_cpu_contexts[cpu];
    if (!ctx || ctx->active || ctx->depth ||
        __ebpfos_successor_publication_cpu_flags[cpu] != 1)
        return BAD_ARGUMENT;
    status = successor_reverify(ctx);
    if (status) return status;
    /* Linux handles a pending inherited local APIC timer before its clock
     * event handler exists by shutting it down.  Do that on every CPU before
     * CPU0 makes the successor interruptible. */
    status = successor_quiesce_inherited_lapic_timer(ctx);
    if (status) return status;
    __ebpfos_successor_publication_cpu_flags[cpu] = 2;
    if (!cpu) {{
        while (!successor_all_cpus_published())
            __asm__ volatile("pause" : : : "memory");
        /* Launch once while the inherited interrupt state is still quiet.
         * Enabling interrupts first can enter the timer portal before this
         * CPU reaches the workload entry. */
        status = successor_launch_if_ready(cpu);
        if (status) return status;
        status = successor_enable_interrupts(ctx);
        if (status) return status;
        status = successor_application_resume_if_ready(cpu);
        if (status) return status;
    }}
    /* Publication state 1 is written only by the irreversible handoff after
     * the bounded all-CPU preflight authenticated cpu_startup_entry.  These
     * CPUs are already online: invoking or resuming that cold CPUHP entry here
     * would repeat online-only lifecycle transitions whose dynamic objects
     * are not successor-owned.  Until such state is admitted and migrated,
     * this executor loop is the successor-owned secondary continuation. */
    for (;;) {{
        status = successor_transaction_step(cpu);
        if (status) return status;
        status = successor_launch_if_ready(cpu);
        if (status) return status;
        status = successor_application_resume_if_ready(cpu);
        if (status) return status;
    }}
}}

__attribute__((section(".text.successor.executor"), used))
int __ebpfos_successor_cpu_bootstrap(struct ebpfos_successor_context *ctx,
                                    u64 entry,
                                    struct ebpfos_successor_invocation *out)
{{
    int status;
    if (!out) return BAD_ARGUMENT;
    status = successor_reverify(ctx);
    if (status) return status;
    ctx->fuel = MAX_EXECUTOR_STEPS;
    return run(ctx, entry, out, 0,
               (struct ebpfos_successor_machine *)0);
}}

__attribute__((section(".text.successor.executor"), used, noinline))
static struct ebpfos_successor_context *owned_context_for_stack(
        u64 address, u32 *owner_cpu)
{{
    struct ebpfos_successor_context *ctx;
    u32 cpu, kind;
    for (cpu = 0; cpu < 4; ++cpu) {{
        for (kind = 0; kind < 3; ++kind) {{
            if (!kind)
                ctx = (struct ebpfos_successor_context *)(unsigned long)
                    __ebpfos_successor_cpu_contexts[cpu];
            else if (kind == 1)
                ctx = (struct ebpfos_successor_context *)(unsigned long)
                    __ebpfos_successor_cpu_portal_contexts[cpu];
            else
                ctx = (struct ebpfos_successor_context *)(unsigned long)
                    __ebpfos_successor_cpu_transaction_contexts[cpu];
            if (ctx && ctx->stack_bytes &&
                address >= ctx->stack_virtual_start &&
                address - ctx->stack_virtual_start < ctx->stack_bytes) {{
                if (owner_cpu) *owner_cpu = cpu;
                return ctx;
            }}
        }}
    }}
    return (struct ebpfos_successor_context *)0;
}}

__attribute__((section(".text.successor.executor"), used, noinline))
static u32 cpu_for_stack(u64 address)
{{
    struct ebpfos_successor_context *ctx;
    u32 cpu, ist;
    ctx = owned_context_for_stack(address, &cpu);
    if (ctx) return cpu;
    for (cpu = 0; cpu < 4; ++cpu) {{
        if (address >= __ebpfos_successor_cpu_stack_lows[cpu] &&
            address < __ebpfos_successor_cpu_stack_highs[cpu])
            return cpu;
        for (ist = 0; ist < 7; ++ist)
            if (__ebpfos_successor_cpu_ist_stack_lows[cpu][ist] &&
                address >= __ebpfos_successor_cpu_ist_stack_lows[cpu][ist] &&
                address < __ebpfos_successor_cpu_ist_stack_highs[cpu][ist])
                return cpu;
    }}
    return 4;
}}

__attribute__((section(".text.successor.executor"), used, noinline))
static struct ebpfos_successor_context *context_for_stack(u64 address)
{{
    struct ebpfos_successor_context *ctx;
    u32 cpu;
    ctx = owned_context_for_stack(address, &cpu);
    if (ctx) return ctx;
    cpu = cpu_for_stack(address);
    if (cpu >= 4) return (struct ebpfos_successor_context *)0;
    return (struct ebpfos_successor_context *)(unsigned long)
        __ebpfos_successor_cpu_portal_contexts[cpu];
}}

__attribute__((section(".text.successor.executor"), used, noinline))
int __ebpfos_successor_record_native_portal_failure(
        struct ebpfos_successor_native_frame *frame, int status,
        struct ebpfos_successor_context *ctx)
{{
    u32 cpu, kind;
    if (!status || status == NOT_PORTAL) return status;
    for (cpu = 0; ctx && cpu < 4; ++cpu) {{
        for (kind = 0; kind < 3; ++kind) {{
            u64 candidate = !kind ? __ebpfos_successor_cpu_contexts[cpu] :
                kind == 1 ? __ebpfos_successor_cpu_portal_contexts[cpu] :
                __ebpfos_successor_cpu_transaction_contexts[cpu];
            if (candidate == (u64)(unsigned long)ctx) goto record;
        }}
    }}
    cpu = frame ? cpu_for_stack((u64)(unsigned long)frame) : 4;
record:
    if (cpu < 4)
        __ebpfos_successor_publication_cpu_failures[cpu] = status;
    return status;
}}

__attribute__((section(".text.successor.executor"), used))
int __ebpfos_successor_native_portal_trap(
        struct ebpfos_successor_context *ctx,
        struct ebpfos_successor_native_frame *frame)
{{
    struct ebpfos_successor_invocation invocation;
    struct ebpfos_successor_portal *portal;
    u8 *encoding;
    u64 saved_fuel;
    u32 index;
    u32 nested;
    int status;
    if (!frame) return BAD_ARGUMENT;
    if (!ctx) {{
        ctx = context_for_stack((u64)(unsigned long)frame);
    }}
    if (!ctx) return BAD_ARGUMENT;
    encoding = resolve(ctx, frame->rip, 6, RIGHT_R | RIGHT_X,
                       RESOURCE_NATIVE_CODE);
    if (!encoding || encoding[0] != 0x0f || encoding[1] != 0x0b)
        return NOT_PORTAL;
    index = get32(encoding + 2);
    if (index >= ctx->portal_count) return NOT_PORTAL;
    portal = &ctx->portals[index];
    if (portal->index != index || portal->direction != PORTAL_NATIVE_TO_BPF ||
        portal->abi != PORTAL_ABI_DIRECT || portal->semantic_target0 ||
        portal->semantic_target1 ||
        indexed_executable(ctx, portal->target, RESOURCE_BPF_CODE,
                           portal->target_resource_index))
        return NOT_PORTAL;
    ctx->native_entry_portal = index;
    invocation.arguments[0] = frame->rdi;
    invocation.arguments[1] = frame->rsi;
    invocation.arguments[2] = frame->rdx;
    invocation.arguments[3] = frame->rcx;
    invocation.arguments[4] = frame->r8;
    invocation.value = 0;
    nested = ctx->active != 0;
    saved_fuel = ctx->fuel;
    /* A native-to-BPF portal is a separately admitted invocation.  Give it
     * the same bounded per-invocation budget whether or not it interrupted an
     * outer executor invocation, then restore the outer remainder.  Sharing
     * the remainder cannot provide continuation: this hardware trap has no
     * saved BPF machine to which an OUT_OF_FUEL yield could return.  Recursive
     * composition remains bounded by MAX_CALL_DEPTH. */
    ctx->fuel = MAX_EXECUTOR_STEPS;
    status = run(ctx, portal->target, &invocation, nested,
                 (struct ebpfos_successor_machine *)0);
    ctx->fuel = saved_fuel;
    if (status) {{
        return __ebpfos_successor_record_native_portal_failure(
            frame, status, ctx);
    }}
    frame->rax = invocation.value;
    frame->rip += 6;
    return OK;
}}
"""


def semantic_families(semantics_path: pathlib.Path,
                      extension_paths: Sequence[pathlib.Path]) \
        -> tuple[list[dict[str, Any]], set[str]]:
    base = whole_image_pages.semantics(semantics_path)
    extension: list[dict[str, Any]] = []
    target_ids: set[str] = set()
    for path in extension_paths:
        values, identities = target_koperation_closure.target_semantics(
            path, {"families": [*base["families"], *extension]})
        extension.extend(values)
        target_ids.update(identities)
    return [*base["families"], *extension], target_ids


def generate(args: argparse.Namespace) -> dict[str, Any]:
    image_dir = pathlib.Path(args.successor_image).resolve()
    portal_dir = pathlib.Path(args.portals).resolve()
    verifier_dir = pathlib.Path(args.verifier).resolve()
    output = pathlib.Path(args.output).resolve()
    semantics_path = pathlib.Path(args.semantics).resolve()
    extension_paths = [pathlib.Path(value).resolve()
                       for value in args.semantic_extension]
    objdump = pathlib.Path(args.objdump).resolve()
    clang = source_component.tool(args.clang_x86)
    if not output.parent.is_dir() or output.exists():
        fail("executor output boundary is invalid")
    image, image_sha = authenticated_input(
        image_dir, "successor-load-image.manifest.json",
        "ebpfos-target-successor-load-image")
    symbol_path = image_dir / "load-symbols.ndjson"
    symbol_artifact = image.get("artifacts", {}).get(symbol_path.name)
    if (not isinstance(symbol_artifact, Mapping) or
            symbol_artifact.get("sha256") !=
            source_component.sha256_file(symbol_path) or
            not isinstance(symbol_artifact.get("records"), int)):
        fail("executor load-symbol identity differs")
    image_symbols = target_component_graph.load_records(
        symbol_path, symbol_artifact["records"])
    layout_path = image_dir / "runtime-section-layout.ndjson"
    layout_artifact = image.get("artifacts", {}).get(layout_path.name)
    if (not isinstance(layout_artifact, Mapping) or
            layout_artifact.get("sha256") !=
            source_component.sha256_file(layout_path) or
            not isinstance(layout_artifact.get("records"), int)):
        fail("executor runtime-layout identity differs")
    runtime_layout = target_component_graph.load_records(
        layout_path, layout_artifact["records"])

    def runtime_symbol_offset(name: str, symbol_type: int) -> int:
        matches = [value for value in image_symbols
                   if value.get("name") == name and
                   value.get("symbol_type") == symbol_type and
                   value.get("donor_resource") is False]
        if len(matches) != 1:
            fail(f"canonical runtime symbol is not unique: {name}")
        symbol = matches[0]
        sections = [value for value in runtime_layout
                    if value.get("load_section_id") == symbol.get("section_id")]
        if len(sections) != 1 or not isinstance(symbol.get("section_offset"), int):
            fail(f"canonical runtime symbol layout is absent: {name}")
        section = sections[0]
        offset = section["virtual_offset"] + symbol["section_offset"]
        if (symbol["section_offset"] < 0 or
                symbol["bytes"] > section["bytes"] - symbol["section_offset"]):
            fail(f"canonical runtime symbol escapes its section: {name}")
        return offset
    code_path = image_dir / "successor-code.bin"
    code_artifact = image.get("artifacts", {}).get(code_path.name)
    if (not isinstance(code_artifact, Mapping) or
            code_artifact.get("sha256") !=
            source_component.sha256_file(code_path) or
            code_artifact.get("bytes") != code_path.stat().st_size):
        fail("executor successor-code identity differs")
    successor_code = code_path.read_bytes()
    memset_symbols = [
        value for value in image_symbols
        if value.get("name") == MEMSET_COMPONENT and
        value.get("arena") == "successor-code" and
        value.get("symbol_type") == whole_image.STT_FUNC and
        isinstance(value.get("bytes"), int) and value["bytes"] > 0 and
        value.get("donor_resource") is False]
    if len(memset_symbols) != 1:
        fail("canonical memset accelerator target is not unique")
    memset_symbol = memset_symbols[0]
    memset_accelerator_identity = source_component.stable_id(
        "successor-canonical-memset-accelerator-v1", image_sha,
        memset_symbol["id"], memset_symbol["arena_offset"],
        memset_symbol["bytes"])
    memset_accelerator_identity_low = int(
        memset_accelerator_identity.removeprefix("sha256:")[:16], 16)
    memcpy_symbols = [
        value for value in image_symbols
        if value.get("name") == MEMCPY_COMPONENT and
        value.get("arena") == "successor-code" and
        value.get("symbol_type") == whole_image.STT_FUNC and
        isinstance(value.get("bytes"), int) and value["bytes"] > 0 and
        value.get("donor_resource") is False]
    if len(memcpy_symbols) != 1:
        fail("canonical memcpy accelerator target is not unique")
    memcpy_symbol = memcpy_symbols[0]
    memcpy_accelerator_identity = source_component.stable_id(
        "successor-canonical-memcpy-accelerator-v1", image_sha,
        memcpy_symbol["id"], memcpy_symbol["arena_offset"],
        memcpy_symbol["bytes"])
    memcpy_accelerator_identity_low = int(
        memcpy_accelerator_identity.removeprefix("sha256:")[:16], 16)
    lapic_events_template_offset = runtime_symbol_offset(
        "lapic_events", whole_image.STT_OBJECT)
    lapic_timer_shutdown_offset = runtime_symbol_offset(
        "lapic_timer_shutdown", whole_image.STT_FUNC)
    portals, portal_sha = authenticated_input(
        portal_dir, "portal-closure.manifest.json",
        "ebpfos-target-successor-portal-closure")
    verifier, verifier_sha = authenticated_input(
        verifier_dir, "verifier-closure.manifest.json",
        "ebpfos-target-successor-verifier-closure")
    if (portals.get("inputs", {}).get("successor_image_manifest_sha256") !=
            image_sha or
            verifier.get("inputs", {}).get("successor_image_manifest_sha256") !=
            image_sha or
            verifier.get("inputs", {}).get("portal_manifest_sha256") != portal_sha):
        fail("executor inputs do not share one authenticated successor image")
    if (verifier.get("successor_reverification_ready") is not True or
            verifier.get("whole_image_fixed_profile_dataflow_verification_complete")
            is not True or
            verifier.get("runtime_authority_profile") !=
            target_successor_verifier.RUNTIME_AUTHORITY_PROFILE):
        fail("successor verifier has not closed the executor authority profile")
    portal_table = portal_records(portal_dir, portals)
    portal_stack_extents, portal_trampoline_runtime_offset, \
        portal_trampoline_indices = bpf_portal_stack_extents(
        portal_dir, portals, portal_table, runtime_layout)
    stack_extent_slots, stack_extent_max_probe, stack_extents = \
        successor_stack_extent_table(
            successor_code, image_symbols, args.successor_stack_frame_bytes,
            runtime_layout, portal_stack_extents)
    portal_abis = [portal_abi(value) for value in portal_table]
    interrupt_enable_portals = []
    for portal, abi in zip(portal_table, portal_abis):
        descriptor = portal.get("semantic_descriptor")
        identities = portal.get("descriptor_identities")
        if (portal.get("direction") == "bpf-to-native" and
                portal.get("provider_kind") == "verified-koperation-leaf" and
                portal.get("native_fallback") == 0 and
                abi == PORTAL_ABI_DIRECT and
                isinstance(descriptor, Mapping) and
                descriptor.get("abi") == "direct" and
                descriptor.get("qualifiers") == "sideeffect" and
                descriptor.get("signature") == "void()" and
                descriptor.get("template") == "sti" and
                descriptor.get("constraints") ==
                "~{memory},~{dirflag},~{fpsr},~{flags}" and
                descriptor.get("arguments") == [] and
                isinstance(identities, list) and len(identities) == 1 and
                identities[0] == descriptor.get("descriptor_identity") and
                isinstance(portal.get("index"), int)):
            interrupt_enable_portals.append(portal)
    if len(interrupt_enable_portals) != 1:
        fail("successor interrupt-enable KOperation is not unique")
    interrupt_enable = interrupt_enable_portals[0]
    if (interrupt_enable["index"] >= len(portal_table) or
            portal_table[interrupt_enable["index"]] is not interrupt_enable):
        fail("successor interrupt-enable portal index is not canonical")
    interrupt_enable_identity_low = int(
        interrupt_enable["descriptor_identities"][0].removeprefix(
            "sha256:")[:16], 16)
    profile_path = verifier_dir / "verifier-profile.json"
    artifact = verifier.get("artifacts", {}).get(profile_path.name)
    if (not isinstance(artifact, dict) or
            artifact.get("sha256") != source_component.sha256_file(profile_path) or
            artifact.get("bytes") != profile_path.stat().st_size):
        fail("executor verifier profile identity differs")
    profile = target_source_closure.load_canonical(profile_path)
    opcodes = observed_opcodes(profile)
    opcode_counts = {
        opcode: profile["opcodes"][f"0x{opcode:02x}"] for opcode in opcodes
    }
    stack_low = profile.get("stack_low_watermark")
    if (not isinstance(stack_low, int) or stack_low >= 0 or
            -stack_low > args.successor_stack_frame_bytes):
        fail("executor stack frame does not cover the verified BPF stack profile")
    source_text = interpreter_source(
        opcodes, args.successor_stack_frame_bytes,
        args.max_call_depth, args.max_steps, interrupt_enable["index"],
        interrupt_enable_identity_low, memset_accelerator_identity_low,
        memcpy_accelerator_identity_low, opcode_counts,
        stack_extent_slots, stack_extent_max_probe,
        portal_trampoline_runtime_offset, portal_trampoline_indices,
        lapic_events_template_offset, lapic_timer_shutdown_offset)
    families, target_ids = semantic_families(semantics_path, extension_paths)
    stage = pathlib.Path(tempfile.mkdtemp(
        prefix=".target-successor-executor-", dir=output.parent))
    try:
        source = stage / "successor-executor.c"
        object_path = stage / "successor-executor.o"
        source.write_text(source_text, encoding="ascii")
        ok, detail = target_source_closure.invoke([
            str(clang), "-target", "x86_64-linux-gnu", "-O2",
            "-ffreestanding", "-fno-builtin", "-fno-stack-protector",
            "-fno-pic", "-mno-red-zone", "-fno-asynchronous-unwind-tables",
            "-fno-unwind-tables", "-fno-vectorize", "-fno-slp-vectorize",
            "-mno-sse", "-mno-sse2", "-mno-mmx",
            "-c", str(source), "-o", str(object_path),
        ], stage)
        if not ok:
            fail(f"successor executor native emission failed: {detail[:4096]}")
        unit = {
            "id": source_component.stable_id(
                "tinyconfig-successor-root-executor-v1",
                source_component.sha256_bytes(source_text.encode("ascii")),
                *(f"{value:02x}" for value in sorted(opcodes))),
            "member": "generated/successor-executor.o",
            "source": "generated/successor-executor.c",
            "source_sha256": source_component.sha256_file(source),
            "object_sha256": source_component.sha256_file(object_path),
            "origin_kind": "generated-policy-free-successor-root-executor",
            "inventory_audit": False,
        }
        semantic_unit, instructions = \
            target_koperation_closure.compile_semantic_object(
                unit, object_path, objdump, families, target_ids)
        unresolved = [value for value in instructions
                      if value["proof_status"] != "semantic-binding-complete"]
        if unresolved:
            detail = ", ".join(
                f"{value['encoding']}:{value['mnemonic']}:"
                f"{value['unresolved_reason']}"
                for value in unresolved[:24])
            fail(f"successor executor x86 semantic closure is incomplete: {detail}")
        expected_symbols = {
            "__ebpfos_successor_root_executor",
            "__ebpfos_successor_native_portal_trap",
            "__ebpfos_successor_ud_root_entry",
            "__ebpfos_successor_cpu_root_entry",
            "__ebpfos_successor_cpu_bootstrap",
            "__ebpfos_successor_cpu_component_probe",
            "__ebpfos_successor_cpu_component_executor",
            "__ebpfos_successor_application_resume",
            "__ebpfos_successor_handoff_preflight",
            "__ebpfos_successor_handoff_publish",
        }
        actual_symbols = {alias for value in semantic_unit["functions"]
                          for alias in value["aliases"]}
        if not expected_symbols <= actual_symbols:
            fail("successor executor object lacks its universal entry symbols")
        (stage / "executor-instructions.ndjson").write_bytes(b"".join(
            source_component.canonical(value) for value in instructions))
        (stage / "executor-semantic-unit.json").write_bytes(
            source_component.canonical(semantic_unit))
        executor_profile = {
            "observed_opcodes": [f"0x{value:02x}" for value in sorted(opcodes)],
            "handled_opcodes": [f"0x{value:02x}" for value in sorted(opcodes)],
            "memory_authority": "successor-epoch-resource-table-runtime-check",
            "runtime_authority_profile":
                target_successor_verifier.RUNTIME_AUTHORITY_PROFILE,
            "loop_bound": "successor-owned-fuel",
            "call_bound": "successor-owned-fixed-call-frame-array",
            "subprogram_stack_clearance":
                "generated-exact-entry-verifier-reachable-tail",
            "subprogram_stack_extent_entries": len(stack_extents),
            "subprogram_stack_extent_full_frames": sum(
                value == args.successor_stack_frame_bytes
                for value in stack_extents.values()),
            "subprogram_stack_extent_zero_frames": sum(
                value == 0 for value in stack_extents.values()),
            "generated_portal_stack_extent_entries":
                len(portal_stack_extents),
            "subprogram_stack_extent_hash_slots": len(stack_extent_slots),
            "subprogram_stack_extent_max_probe": stack_extent_max_probe,
            "indirect_control": "successor-executable-resource-check",
            "native_portals": "authenticated-index-and-executable-resource-check",
            "canonical_memset_accelerator_identity":
                memset_accelerator_identity,
            "canonical_memset_component_identity": memset_symbol["id"],
            "canonical_memcpy_accelerator_identity":
                memcpy_accelerator_identity,
            "canonical_memcpy_component_identity": memcpy_symbol["id"],
            "portal_abi": "generated-descriptor-profile-fail-closed-dispatch",
            "root_entries": sorted(expected_symbols),
            "policy_surface": 0,
            "donor_resource": False,
        }
        (stage / "executor-profile.json").write_bytes(
            source_component.canonical(executor_profile))
        artifacts = {}
        for name, records in (
                (source.name, None), (object_path.name, None),
                ("executor-instructions.ndjson", len(instructions)),
                ("executor-semantic-unit.json", None),
                ("executor-profile.json", None)):
            path = stage / name
            artifacts[name] = {
                "file": name, "bytes": path.stat().st_size,
                "sha256": source_component.sha256_file(path),
            }
            if records is not None:
                artifacts[name]["records"] = records
        manifest = {
            "artifact_kind": "ebpfos-target-successor-executor-closure",
            "format_version": FORMAT_VERSION,
            "inputs": {
                "generator_sha256": source_component.sha256_file(
                    pathlib.Path(__file__).resolve()),
                "successor_image_manifest_sha256": image_sha,
                "portal_manifest_sha256": portal_sha,
                "verifier_manifest_sha256": verifier_sha,
                "semantics_sha256": source_component.sha256_file(semantics_path),
                "semantic_extensions": [
                    {"file": path.name,
                     "sha256": source_component.sha256_file(path)}
                    for path in extension_paths],
                "clang_x86_sha256": source_component.sha256_file(clang),
                "objdump_sha256": source_component.sha256_file(objdump),
                "stack_frame_bytes": args.successor_stack_frame_bytes,
                "verified_stack_low_watermark": stack_low,
                "max_call_depth": args.max_call_depth,
                "max_steps": args.max_steps,
                "interrupt_enable_portal": interrupt_enable["index"],
                "interrupt_enable_descriptor_identity":
                    interrupt_enable["descriptor_identities"][0],
                "canonical_memset_accelerator_identity":
                    memset_accelerator_identity,
                "canonical_memset_component_identity": memset_symbol["id"],
                "canonical_memcpy_accelerator_identity":
                    memcpy_accelerator_identity,
                "canonical_memcpy_component_identity": memcpy_symbol["id"],
            },
            "counts": {
                "observed_opcodes": len(opcodes),
                "handled_opcodes": len(opcodes),
                "x86_instructions": len(instructions),
                "x86_semantic_bindings": len(instructions),
                "unresolved_semantics": 0,
                "policy_roots": 0,
                "universal_root_entries": len(expected_symbols),
                "dynamic_gs_load64_portals": portal_abis.count(
                    PORTAL_ABI_DYNAMIC_GS_LOAD64),
                "unbound_dynamic_immediate_portals": portal_abis.count(
                    PORTAL_ABI_UNBOUND_DYNAMIC_IMMEDIATE),
                "logical_stack_portals": sum(
                    portal_abis.count(value) for value in (
                        PORTAL_ABI_STACK_POINTER_READ,
                        PORTAL_ABI_STACK_POINTER_WRITE,
                        PORTAL_ABI_STACK_CALL,
                        PORTAL_ABI_IRQ_STACK_CALL,
                        PORTAL_ABI_STACK_PASSTHROUGH_UNARY_CALL,
                        PORTAL_ABI_PAGE_CLEAR,
                        PORTAL_ABI_USER_CLEAR)),
                "page_clear_portals": portal_abis.count(
                    PORTAL_ABI_PAGE_CLEAR),
                "user_clear_portals": portal_abis.count(
                    PORTAL_ABI_USER_CLEAR),
                "user_access_portals": sum(
                    portal_abis.count(value) for value in (
                        PORTAL_ABI_USER_ACCESS_ENABLE,
                        PORTAL_ABI_USER_ACCESS_DISABLE)),
                "user_copy_string_portals": portal_abis.count(
                    PORTAL_ABI_USER_COPY_STRING),
                "canonical_memory_accelerators": 2,
                "unknown": 0, "native_fallback": 0,
            },
            "artifacts": artifacts,
            "opcode_profile_complete": True,
            "successor_memory_authority_enforced": True,
            "successor_loop_and_call_bounds_enforced": True,
            "policy_free_universal_executor_complete": True,
            "native_instruction_semantic_closure_complete": True,
            "dynamic_portal_abi_fail_closed": True,
            "interrupt_enable_koperation_bound": True,
            "canonical_memset_accelerator_hash_bound": True,
            "canonical_memcpy_accelerator_hash_bound": True,
            "relocation_application_required": True,
            "root_publication_required": True,
            "publication_ready": False,
            "execution_ready": False,
            "boundary": {
                "executor": "mechanism only; all OS policy remains canonical BPF",
                "resources": "only current-epoch successor resource table entries are reachable",
                "native_fallback": "forbidden",
            },
        }
        (stage / "executor-closure.manifest.json").write_bytes(
            source_component.canonical(manifest))
        stage.rename(output)
        return manifest
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--successor-image", required=True)
    parser.add_argument("--portals", required=True)
    parser.add_argument("--verifier", required=True)
    parser.add_argument("--semantics", required=True)
    parser.add_argument("--semantic-extension", required=True, action="append")
    parser.add_argument("--output", required=True)
    parser.add_argument("--clang-x86", default="/usr/bin/clang")
    parser.add_argument("--objdump", default="/usr/bin/objdump")
    parser.add_argument("--successor-stack-frame-bytes", type=int, required=True)
    parser.add_argument("--max-call-depth", type=int, default=16)
    parser.add_argument("--max-steps", type=int, default=100000000)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    try:
        manifest = generate(parse_args(sys.argv[1:] if argv is None else argv))
    except (ExecutorError, target_source_closure.ClosureError,
            target_koperation_closure.KOperationClosureError,
            whole_image.WholeImageError, whole_image_pages.PageError,
            OSError, UnicodeError, json.JSONDecodeError) as error:
        print(f"target-successor-executor: {error}", file=sys.stderr)
        return 2
    counts = manifest["counts"]
    print("TARGET_SUCCESSOR_EXECUTOR_INCOMPLETE opcodes=%d x86=%d "
          "semantic_bindings=%d policy_roots=0 unknown=0 native_fallback=0 "
          "relocation_application_required=1 execution_ready=0" % (
              counts["observed_opcodes"], counts["x86_instructions"],
              counts["x86_semantic_bindings"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
