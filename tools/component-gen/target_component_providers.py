#!/usr/bin/env python3
"""Instantiate ordinary canonical providers for the tinyconfig component graph.

The input graph has already classified every whole-image import.  This stage
emits executable BPF bodies only for target-independent component operations:
memory/scalar operations, i128 lowering, typed indirect portals and the exact
SysV integer/pointer variadic profile selected by the tinyconfig closure.
KOperations, assembly semantic components, state and linker boundaries remain
explicit successor-loader obligations; they are never replaced by stubs.
"""

from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Mapping, Sequence

import elf_audit
import source_component
import target_component_graph
import target_source_closure
import whole_image


FORMAT_VERSION = 1
CANONICAL_KIND = "generated-canonical-bpf-component"
LEAF_TYPES = {"void", "ptr", "i1", "i8", "i16", "i32", "i64"}


class ProviderError(ValueError):
    pass


def fail(message: str) -> None:
    raise ProviderError(message)


def run(command: Sequence[str], cwd: pathlib.Path, what: str) -> None:
    try:
        result = subprocess.run(
            list(command), cwd=cwd, env=elf_audit.controlled_environment(),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except OSError as error:
        fail(f"{what} failed: {error}")
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()
        fail(f"{what} failed: {detail[:8192]}")


def authenticated_graph(directory: pathlib.Path) \
        -> tuple[dict[str, Any], list[dict[str, Any]]]:
    manifest_path = directory / "component-graph.manifest.json"
    manifest = target_source_closure.load_canonical(manifest_path)
    counts = manifest.get("counts", {})
    artifacts = manifest.get("artifacts", {})
    if (manifest.get("artifact_kind") != "ebpfos-target-component-graph" or
            manifest.get("format_version") != FORMAT_VERSION or
            manifest.get("llvm_link_complete") is not True or
            manifest.get("bpf_codegen_complete") is not True or
            manifest.get("provider_classification_complete") is not True or
            counts.get("unresolved_providers") != 0 or
            counts.get("unknown") != 0 or counts.get("native_fallback") != 0):
        fail("component graph is not a complete authenticated classification")
    for name in ("successor.whole.ll", "successor.whole.bpf.o",
                 "providers.ndjson", "runtime-relocations.ndjson"):
        path = directory / name
        artifact = artifacts.get(name)
        if (not isinstance(artifact, dict) or artifact.get("file") != name or
                artifact.get("sha256") != source_component.sha256_file(path) or
                artifact.get("bytes") != path.stat().st_size):
            fail(f"component graph artifact identity differs: {name}")
    providers = target_component_graph.load_records(
        directory / "providers.ndjson", artifacts["providers.ndjson"]["records"])
    if len(providers) != counts["bpf_undefined_symbols"]:
        fail("provider record cardinality differs")
    if any(value.get("native_fallback") != 0 or
           value.get("instantiation") != "required" for value in providers):
        fail("provider record weakens successor instantiation")
    return manifest, providers


def semantic_sources(records: Sequence[Mapping[str, Any]]) \
        -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    definitions: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    wide: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for record in records:
        for value in record.get("variadic_component_frame_bindings", []):
            if value.get("kind") == "canonical-variadic-definition":
                definitions[value["symbol"]].append(value)
        for value in record.get("wide_component_frame_bindings", []):
            wide[value["symbol"]].append(value)

    def unique(grouped: Mapping[str, Sequence[Mapping[str, Any]]], what: str) \
            -> dict[str, dict[str, Any]]:
        result = {}
        for symbol, values in grouped.items():
            encoded = {source_component.canonical(value) for value in values}
            if len(encoded) != 1:
                fail(f"{what} semantic descriptor is ambiguous: {symbol}")
            result[symbol] = json.loads(next(iter(encoded)))
        return result

    return unique(definitions, "variadic definition"), unique(wide, "wide ABI")


def llvm_type(argument: str) -> str:
    match = re.match(r"\s*(ptr|i(?:1|8|16|32|64))(?:\s|$)", argument)
    if match is None:
        fail(f"provider ABI has a non-leaf type: {argument}")
    return match.group(1)


def frame_type(types: Sequence[str]) -> str:
    if not types or any(value not in LEAF_TYPES - {"void"} for value in types):
        fail("provider frame has an invalid leaf profile")
    return "{ " + ", ".join(types) + " }"


def gep(structure: str, base: str, index: int, name: str) -> list[str]:
    return [f"  %{name} = getelementptr inbounds {structure}, ptr {base}, "
            f"i32 0, i32 {index}"]


def load_fields(structure: str, types: Sequence[str], base: str,
                prefix: str = "arg") -> tuple[list[str], list[str]]:
    lines: list[str] = []
    values = []
    for index, value_type in enumerate(types):
        pointer = f"{prefix}.ptr.{index}"
        value = f"{prefix}.{index}"
        lines.extend(gep(structure, base, index, pointer))
        lines.append(f"  %{value} = load {value_type}, ptr %{pointer}, "
                     f"align {min(8, max(1, int(value_type[1:]) // 8)) if value_type.startswith('i') else 8}")
        values.append("%" + value)
    return lines, values


def signed_division(symbol: str, value_type: str, remainder: bool) -> str:
    bits = int(value_type[1:])
    operation = "urem" if remainder else "udiv"
    sign_source = "%left.sign" if remainder else "%quotient.sign"
    return f"""\
define dso_local {value_type} @{symbol}({value_type} %left, {value_type} %right) {{
entry:
  %right.zero = icmp eq {value_type} %right, 0
  br i1 %right.zero, label %undefined, label %compute
compute:
  %left.sign = ashr {value_type} %left, {bits - 1}
  %right.sign = ashr {value_type} %right, {bits - 1}
  %left.xor = xor {value_type} %left, %left.sign
  %left.abs = sub {value_type} %left.xor, %left.sign
  %right.xor = xor {value_type} %right, %right.sign
  %right.abs = sub {value_type} %right.xor, %right.sign
  %magnitude = {operation} {value_type} %left.abs, %right.abs
  %quotient.sign = xor {value_type} %left.sign, %right.sign
  %signed.xor = xor {value_type} %magnitude, {sign_source}
  %signed = sub {value_type} %signed.xor, {sign_source}
  ret {value_type} %signed
undefined:
  ret {value_type} 0
}}
"""


def memory_provider(symbol: str, source: str) -> str:
    if source == "llvm.memset.p0.i64":
        return f"""\
define dso_local void @{symbol}(ptr %destination, i8 %value, i64 %length, i1 %isvolatile) {{
entry:
  %value64 = zext i8 %value to i64
  %pattern = mul i64 %value64, 72340172838076673
  %destination.bits = ptrtoint ptr %destination to i64
  %destination.low = and i64 %destination.bits, 7
  %destination.aligned = icmp eq i64 %destination.low, 0
  br i1 %destination.aligned, label %wide.condition, label %byte.condition
wide.condition:
  %wide.index = phi i64 [ 0, %entry ], [ %wide.next, %wide.body ]
  %wide.remaining = sub i64 %length, %wide.index
  %wide.ready = icmp uge i64 %wide.remaining, 32
  br i1 %wide.ready, label %wide.body, label %word.condition
wide.body:
  %wide.target.0 = getelementptr i8, ptr %destination, i64 %wide.index
  store volatile i64 %pattern, ptr %wide.target.0, align 8
  %wide.index.8 = add i64 %wide.index, 8
  %wide.target.8 = getelementptr i8, ptr %destination, i64 %wide.index.8
  store volatile i64 %pattern, ptr %wide.target.8, align 8
  %wide.index.16 = add i64 %wide.index, 16
  %wide.target.16 = getelementptr i8, ptr %destination, i64 %wide.index.16
  store volatile i64 %pattern, ptr %wide.target.16, align 8
  %wide.index.24 = add i64 %wide.index, 24
  %wide.target.24 = getelementptr i8, ptr %destination, i64 %wide.index.24
  store volatile i64 %pattern, ptr %wide.target.24, align 8
  %wide.next = add i64 %wide.index, 32
  br label %wide.condition
word.condition:
  %word.index = phi i64 [ %wide.index, %wide.condition ], [ %word.next, %word.body ]
  %word.remaining = sub i64 %length, %word.index
  %word.ready = icmp uge i64 %word.remaining, 8
  br i1 %word.ready, label %word.body, label %byte.condition
word.body:
  %word.target = getelementptr i8, ptr %destination, i64 %word.index
  store volatile i64 %pattern, ptr %word.target, align 8
  %word.next = add i64 %word.index, 8
  br label %word.condition
byte.condition:
  %byte.index = phi i64 [ 0, %entry ], [ %word.index, %word.condition ], [ %byte.next, %byte.body ]
  %done = icmp uge i64 %byte.index, %length
  br i1 %done, label %exit, label %byte.body
byte.body:
  %byte.target = getelementptr i8, ptr %destination, i64 %byte.index
  store volatile i8 %value, ptr %byte.target, align 1
  %byte.next = add i64 %byte.index, 1
  br label %byte.condition
exit:
  ret void
}}
"""
    if source == "llvm.memcpy.p0.p0.i64":
        # Runtime pointer-to-integer alignment checks erase BPF pointer
        # provenance. memcpy has no overlap requirement, so a typed byte
        # copy is correct at every alignment without scalarizing either
        # pointer.
        return f"""\
define dso_local void @{symbol}(ptr %destination, ptr %source, i64 %length, i1 %isvolatile) {{
entry:
  br label %condition
condition:
  %index = phi i64 [ 0, %entry ], [ %next, %body ]
  %done = icmp uge i64 %index, %length
  br i1 %done, label %exit, label %body
body:
  %source.byte = getelementptr i8, ptr %source, i64 %index
  %value = load volatile i8, ptr %source.byte, align 1
  %destination.byte = getelementptr i8, ptr %destination, i64 %index
  store volatile i8 %value, ptr %destination.byte, align 1
  %next = add i64 %index, 1
  br label %condition
exit:
  ret void
}}
"""
    if source != "llvm.memmove.p0.p0.i64":
        fail(f"unsupported canonical memory provider: {source}")
    direction = "icmp ugt ptr %destination, %source"
    return f"""\
define dso_local void @{symbol}(ptr %destination, ptr %source, i64 %length, i1 %isvolatile) {{
entry:
  %destination.bits = ptrtoint ptr %destination to i64
  %source.bits = ptrtoint ptr %source to i64
  %align.bits = or i64 %destination.bits, %source.bits
  %align.low = and i64 %align.bits, 7
  %aligned = icmp eq i64 %align.low, 0
  %backward = {direction}
  br i1 %backward, label %backward.entry, label %forward.entry
forward.entry:
  br i1 %aligned, label %forward.word.condition, label %forward.byte.condition
forward.word.condition:
  %forward.word.index = phi i64 [ 0, %forward.entry ], [ %forward.word.next, %forward.word.body ]
  %forward.remaining = sub i64 %length, %forward.word.index
  %forward.word.ready = icmp uge i64 %forward.remaining, 8
  br i1 %forward.word.ready, label %forward.word.body, label %forward.byte.condition
forward.word.body:
  %forward.word.source = getelementptr i8, ptr %source, i64 %forward.word.index
  %forward.word.value = load volatile i64, ptr %forward.word.source, align 8
  %forward.word.target = getelementptr i8, ptr %destination, i64 %forward.word.index
  store volatile i64 %forward.word.value, ptr %forward.word.target, align 8
  %forward.word.next = add i64 %forward.word.index, 8
  br label %forward.word.condition
forward.byte.condition:
  %forward.byte.index = phi i64 [ 0, %forward.entry ], [ %forward.word.index, %forward.word.condition ], [ %forward.byte.next, %forward.byte.body ]
  %forward.done = icmp uge i64 %forward.byte.index, %length
  br i1 %forward.done, label %exit, label %forward.byte.body
forward.byte.body:
  %forward.byte.source = getelementptr i8, ptr %source, i64 %forward.byte.index
  %forward.byte.value = load volatile i8, ptr %forward.byte.source, align 1
  %forward.byte.target = getelementptr i8, ptr %destination, i64 %forward.byte.index
  store volatile i8 %forward.byte.value, ptr %forward.byte.target, align 1
  %forward.byte.next = add i64 %forward.byte.index, 1
  br label %forward.byte.condition
backward.entry:
  br i1 %aligned, label %backward.word.condition, label %backward.byte.condition
backward.word.condition:
  %backward.word.index = phi i64 [ %length, %backward.entry ], [ %backward.word.next, %backward.word.body ]
  %backward.word.ready = icmp uge i64 %backward.word.index, 8
  br i1 %backward.word.ready, label %backward.word.body, label %backward.byte.condition
backward.word.body:
  %backward.word.next = sub i64 %backward.word.index, 8
  %backward.word.source = getelementptr i8, ptr %source, i64 %backward.word.next
  %backward.word.value = load volatile i64, ptr %backward.word.source, align 8
  %backward.word.target = getelementptr i8, ptr %destination, i64 %backward.word.next
  store volatile i64 %backward.word.value, ptr %backward.word.target, align 8
  br label %backward.word.condition
backward.byte.condition:
  %backward.byte.index = phi i64 [ %length, %backward.entry ], [ %backward.word.index, %backward.word.condition ], [ %backward.byte.next, %backward.byte.body ]
  %backward.done = icmp eq i64 %backward.byte.index, 0
  br i1 %backward.done, label %exit, label %backward.byte.body
backward.byte.body:
  %backward.byte.next = sub i64 %backward.byte.index, 1
  %backward.byte.source = getelementptr i8, ptr %source, i64 %backward.byte.next
  %backward.byte.value = load volatile i8, ptr %backward.byte.source, align 1
  %backward.byte.target = getelementptr i8, ptr %destination, i64 %backward.byte.next
  store volatile i8 %backward.byte.value, ptr %backward.byte.target, align 1
  br label %backward.byte.condition
exit:
  ret void
}}
"""


def scalar_provider(symbol: str, descriptor: Mapping[str, Any]) -> str:
    source = descriptor["source_symbol"]
    if source in {"sdiv", "srem"}:
        match = re.search(r"_(i(?:32|64))$", symbol)
        if match is None:
            fail("signed division provider lacks an exact width")
        return signed_division(symbol, match.group(1), source == "srem")
    if source.startswith("llvm.mem"):
        return memory_provider(symbol, source)
    if source == "llvm.ctlz.i64":
        return f"""\
define dso_local i64 @{symbol}(i64 %value, i1 %zero_undefined) {{
entry:
  br label %condition
condition:
  %count = phi i64 [ 0, %entry ], [ %next, %step ]
  %shifted = lshr i64 -9223372036854775808, %count
  %masked = and i64 %value, %shifted
  %found = icmp ne i64 %masked, 0
  br i1 %found, label %exit, label %step
step:
  %next = add i64 %count, 1
  %done = icmp eq i64 %next, 64
  br i1 %done, label %zero, label %condition
zero:
  ret i64 64
exit:
  ret i64 %count
}}
"""
    fail(f"unsupported canonical scalar provider: {source}")


def overflow_provider(symbol: str, descriptor: Mapping[str, Any]) -> str:
    match = re.fullmatch(
        r"llvm\.(?P<sign>[us])(?P<operation>add|mul)\.with\.overflow\."
        r"(?P<type>i(?:32|64))", descriptor["source_symbol"])
    if match is None:
        fail("unsupported overflow component profile")
    value_type = match.group("type")
    structure = frame_type([value_type, "i1"])
    operation = match.group("operation")
    sign = match.group("sign")
    lines = [
        f"define dso_local void @{symbol}(ptr %result.frame, {value_type} %left, "
        f"{value_type} %right) {{", "entry:",
        f"  %result = {operation} {value_type} %left, %right",
    ]
    if operation == "add" and sign == "u":
        lines.append(f"  %overflow = icmp ult {value_type} %result, %left")
    elif operation == "add":
        lines.extend((
            f"  %left.changed = xor {value_type} %left, %result",
            f"  %right.changed = xor {value_type} %right, %result",
            f"  %both.changed = and {value_type} %left.changed, %right.changed",
            f"  %overflow = icmp slt {value_type} %both.changed, 0",
        ))
    elif sign == "u":
        lines.extend((
            f"  %right.zero = icmp eq {value_type} %right, 0",
            "  br i1 %right.zero, label %multiply.zero, label %multiply.check",
            "multiply.check:",
            f"  %recovered = udiv {value_type} %result, %right",
            f"  %multiply.overflow = icmp ne {value_type} %recovered, %left",
            "  br label %multiply.done",
            "multiply.zero:",
            "  br label %multiply.done",
            "multiply.done:",
            "  %overflow = phi i1 [ %multiply.overflow, %multiply.check ], "
            "[ false, %multiply.zero ]",
        ))
    else:
        fail("signed multiplication overflow is outside the admitted profile")
    lines.extend(gep(structure, "%result.frame", 0, "result.pointer"))
    lines.append(f"  store {value_type} %result, ptr %result.pointer, align 8")
    lines.extend(gep(structure, "%result.frame", 1, "overflow.pointer"))
    lines.extend(("  store i1 %overflow, ptr %overflow.pointer, align 1",
                  "  ret void", "}", ""))
    return "\n".join(lines)


def i128_provider(symbol: str, descriptor: Mapping[str, Any]) -> str:
    operation = descriptor["operation"]
    if operation.startswith("icmp."):
        predicate = operation.removeprefix("icmp.")
        if predicate not in {"sgt", "sle"}:
            fail(f"unsupported i128 comparison: {predicate}")
        invert = "true" if predicate == "sle" else "false"
        return f"""\
define dso_local i1 @{symbol}(i64 %left.low, i64 %left.high, i64 %right.low, i64 %right.high) {{
entry:
  %high.greater = icmp sgt i64 %left.high, %right.high
  %high.equal = icmp eq i64 %left.high, %right.high
  %low.greater = icmp ugt i64 %left.low, %right.low
  %equal.and.low = and i1 %high.equal, %low.greater
  %greater = or i1 %high.greater, %equal.and.low
  %result = xor i1 %greater, {invert}
  ret i1 %result
}}
"""
    arguments = 5 if operation == "lshr" else 6
    structure = frame_type(["i64"] * arguments)
    lines = [f"define dso_local void @{symbol}(ptr %frame) {{", "entry:"]
    loaded, values = load_fields(structure, ["i64"] * arguments, "%frame", "word")
    lines.extend(loaded)
    left_low, left_high = values[2], values[3]
    if operation == "add":
        right_low, right_high = values[4], values[5]
        lines.extend((
            f"  %result.low = add i64 {left_low}, {right_low}",
            f"  %carry.flag = icmp ult i64 %result.low, {left_low}",
            "  %carry = zext i1 %carry.flag to i64",
            f"  %high.sum = add i64 {left_high}, {right_high}",
            "  %result.high = add i64 %high.sum, %carry",
        ))
    elif operation == "mul":
        right_low, right_high = values[4], values[5]
        mask = "4294967295"
        lines.extend((
            f"  %a0 = and i64 {left_low}, {mask}",
            f"  %a1 = lshr i64 {left_low}, 32",
            f"  %b0 = and i64 {right_low}, {mask}",
            f"  %b1 = lshr i64 {right_low}, 32",
            "  %p00 = mul i64 %a0, %b0",
            "  %p01 = mul i64 %a0, %b1",
            "  %p10 = mul i64 %a1, %b0",
            "  %p11 = mul i64 %a1, %b1",
            "  %p00.high = lshr i64 %p00, 32",
            f"  %p01.low = and i64 %p01, {mask}",
            f"  %p10.low = and i64 %p10, {mask}",
            "  %middle.0 = add i64 %p00.high, %p01.low",
            "  %middle = add i64 %middle.0, %p10.low",
            f"  %p00.low = and i64 %p00, {mask}",
            "  %middle.low = shl i64 %middle, 32",
            "  %result.low = or i64 %p00.low, %middle.low",
            "  %p01.high = lshr i64 %p01, 32",
            "  %p10.high = lshr i64 %p10, 32",
            "  %middle.high = lshr i64 %middle, 32",
            "  %high.0 = add i64 %p11, %p01.high",
            "  %high.1 = add i64 %high.0, %p10.high",
            "  %unsigned.high = add i64 %high.1, %middle.high",
            f"  %cross.0 = mul i64 {left_low}, {right_high}",
            f"  %cross.1 = mul i64 {left_high}, {right_low}",
            "  %high.2 = add i64 %unsigned.high, %cross.0",
            "  %result.high = add i64 %high.2, %cross.1",
        ))
    elif operation == "lshr":
        shift = values[4]
        lines.extend((
            f"  %shift.zero = icmp eq i64 {shift}, 0",
            "  br i1 %shift.zero, label %shift.identity, label %shift.nonzero",
            "shift.nonzero:",
            f"  %shift.low = icmp ult i64 {shift}, 64",
            "  br i1 %shift.low, label %shift.below64, label %shift.atleast64",
            "shift.below64:",
            f"  %inverse = sub i64 64, {shift}",
            f"  %low.base = lshr i64 {left_low}, {shift}",
            f"  %low.carry = shl i64 {left_high}, %inverse",
            "  %low.below64 = or i64 %low.base, %low.carry",
            f"  %high.below64 = lshr i64 {left_high}, {shift}",
            "  br label %shift.done",
            "shift.atleast64:",
            f"  %shift.valid = icmp ult i64 {shift}, 128",
            "  br i1 %shift.valid, label %shift.below128, label %shift.invalid",
            "shift.below128:",
            f"  %high.shift = sub i64 {shift}, 64",
            f"  %low.below128 = lshr i64 {left_high}, %high.shift",
            "  br label %shift.done",
            "shift.identity:",
            "  br label %shift.done",
            "shift.invalid:",
            "  br label %shift.done",
            "shift.done:",
            f"  %result.low = phi i64 [ {left_low}, %shift.identity ], "
            "[ %low.below64, %shift.below64 ], [ %low.below128, %shift.below128 ], "
            "[ 0, %shift.invalid ]",
            f"  %result.high = phi i64 [ {left_high}, %shift.identity ], "
            "[ %high.below64, %shift.below64 ], [ 0, %shift.below128 ], "
            "[ 0, %shift.invalid ]",
        ))
    else:
        fail(f"unsupported i128 operation: {operation}")
    lines.extend(gep(structure, "%frame", 0, "result.low.pointer"))
    lines.append("  store i64 %result.low, ptr %result.low.pointer, align 8")
    lines.extend(gep(structure, "%frame", 1, "result.high.pointer"))
    lines.extend(("  store i64 %result.high, ptr %result.high.pointer, align 8",
                  "  ret void", "}", ""))
    return "\n".join(lines)


def indirect_provider(symbol: str, descriptor: Mapping[str, Any]) -> str:
    result_type = descriptor["return_type"]
    types = descriptor["types"]
    if result_type not in LEAF_TYPES or any(value not in LEAF_TYPES - {"void"}
                                            for value in types):
        fail("indirect portal has an unsupported ABI")
    outer = frame_type(["ptr", *types])
    lines = [f"define dso_local {result_type} @{symbol}(ptr %frame) {{", "entry:"]
    lines.extend(gep(outer, "%frame", 0, "target.pointer"))
    lines.append("  %target = load ptr, ptr %target.pointer, align 8")
    lines.extend(gep(outer, "%frame", 1, "arguments"))
    prefix = "" if result_type == "void" else "%result = "
    lines.append(f"  {prefix}call {result_type} %target(ptr %arguments)")
    lines.append("  ret void" if result_type == "void" else
                 f"  ret {result_type} %result")
    lines.extend(("}", ""))
    return "\n".join(lines)


def store_slot(value_type: str, value: str, slot: int) -> list[str]:
    lines = [f"  %slot.pointer.{slot} = getelementptr i64, ptr %backing, i64 {slot}"]
    if value_type == "ptr":
        lines.append(f"  %slot.value.{slot} = ptrtoint ptr {value} to i64")
    elif value_type == "i64":
        lines.append(f"  %slot.value.{slot} = or i64 {value}, 0")
    else:
        lines.append(f"  %slot.value.{slot} = zext {value_type} {value} to i64")
    lines.append(f"  store i64 %slot.value.{slot}, ptr %slot.pointer.{slot}, align 8")
    return lines


def variadic_portal(symbol: str, descriptor: Mapping[str, Any],
                    definitions: Mapping[str, Mapping[str, Any]],
                    wide: Mapping[str, Mapping[str, Any]]) -> str:
    source = descriptor["source_symbol"]
    definition = definitions.get(source)
    if definition is None:
        fail(f"variadic portal lacks its source definition: {source}")
    types = descriptor["types"]
    fixed_types = [llvm_type(value) for value in definition["fixed_arguments"]]
    if types[:len(fixed_types)] != fixed_types:
        fail(f"variadic portal fixed ABI differs: {symbol}")
    result_type = descriptor["return_type"]
    if result_type != definition["return_type"]:
        fail(f"variadic portal return ABI differs: {symbol}")
    input_frame = frame_type(types)
    slots = max(6, len(types))
    backing_identity = source_component.stable_id(
        "tinyconfig-variadic-percpu-backing-v1", symbol,
        descriptor["descriptor_identity"], *types).removeprefix("sha256:")
    backing = "__ebpfos_component_vararg_backing_" + backing_identity
    lines = [
        f"@{backing} = internal global [{slots} x i64] zeroinitializer, "
        'section ".data..percpu", align 16', "",
        f"define dso_local {result_type} @{symbol}(ptr %frame) {{", "entry:",
        f"  %backing = getelementptr inbounds [{slots} x i64], "
        f"ptr @{backing}, i32 0, i32 0"]
    loaded, values = load_fields(input_frame, types, "%frame", "portal.arg")
    lines.extend(loaded)
    for index, (value_type, value) in enumerate(zip(types, values)):
        lines.extend(store_slot(value_type, value, index))
    call_result = "" if result_type == "void" else "%result = "
    if source in wide:
        wide_types = wide[source]["types"]
        if wide_types != [*fixed_types, "ptr"]:
            fail(f"variadic wide ABI differs: {source}")
        wide_frame = frame_type(wide_types)
        lines.append(f"  %wide.frame = alloca {wide_frame}, align 8")
        for index, (value_type, value) in enumerate(
                zip(fixed_types, values[:len(fixed_types)])):
            lines.extend(gep(wide_frame, "%wide.frame", index,
                             f"wide.pointer.{index}"))
            lines.append(f"  store {value_type} {value}, ptr %wide.pointer.{index}, "
                         f"align {8 if value_type in {'ptr', 'i64'} else max(1, int(value_type[1:]) // 8)}")
        lines.extend(gep(wide_frame, "%wide.frame", len(fixed_types),
                         "wide.vararg.pointer"))
        lines.append("  store ptr %backing, ptr %wide.vararg.pointer, align 8")
        lines.append(f"  {call_result}call {result_type} @{source}(ptr %wide.frame)")
    else:
        arguments = [f"{value_type} {value}" for value_type, value in
                     zip(fixed_types, values[:len(fixed_types)])]
        arguments.append("ptr %backing")
        if len(arguments) > 5:
            fail(f"unframed variadic source exceeds BPF call ABI: {source}")
        lines.append(f"  {call_result}call {result_type} @{source}"
                     f"({', '.join(arguments)})")
    lines.append("  ret void" if result_type == "void" else
                 f"  ret {result_type} %result")
    lines.extend(("}", ""))
    return "\n".join(lines)


def variadic_declarations(providers: Sequence[Mapping[str, Any]],
                          definitions: Mapping[str, Mapping[str, Any]],
                          wide: Mapping[str, Mapping[str, Any]]) -> str:
    declarations = {}
    for provider in providers:
        descriptor = provider.get("semantic_descriptor", {})
        if descriptor.get("kind") != "typed-variadic-component-frame":
            continue
        source = descriptor["source_symbol"]
        definition = definitions.get(source)
        if definition is None:
            fail(f"variadic portal lacks its source declaration: {source}")
        result_type = definition["return_type"]
        fixed_types = [llvm_type(value) for value in definition["fixed_arguments"]]
        arguments = ["ptr"] if source in wide else [*fixed_types, "ptr"]
        declaration = f"declare {result_type} @{source}({', '.join(arguments)})"
        if source in declarations and declarations[source] != declaration:
            fail(f"variadic source declaration is ambiguous: {source}")
        declarations[source] = declaration
    return "\n".join(declarations[name] for name in sorted(declarations)) + "\n\n"


def variadic_cursor(symbol: str, descriptor: Mapping[str, Any],
                    definitions: Mapping[str, Mapping[str, Any]]) -> str:
    source = descriptor["source_symbol"]
    definition = definitions.get(source)
    if definition is None:
        fail(f"variadic cursor lacks its source definition: {source}")
    fixed = len(definition["fixed_arguments"])
    if fixed > 6:
        fail(f"variadic cursor exceeds SysV GP profile: {source}")
    if descriptor["operation"] == "end":
        return f"""\
define dso_local void @{symbol}(ptr %cursor, ptr %backing) {{
entry:
  ret void
}}
"""
    if descriptor["operation"] != "start":
        fail("unsupported variadic cursor operation")
    cursor_type = "{ i32, i32, ptr, ptr }"
    lines = [f"define dso_local void @{symbol}(ptr %cursor, ptr %backing) {{",
             "entry:"]
    for index, name in enumerate(("gp", "fp", "overflow", "registers")):
        lines.extend(gep(cursor_type, "%cursor", index, name + ".pointer"))
    lines.extend((
        f"  store i32 {fixed * 8}, ptr %gp.pointer, align 4",
        "  store i32 48, ptr %fp.pointer, align 4",
        "  %overflow = getelementptr i64, ptr %backing, i64 6",
        "  store ptr %overflow, ptr %overflow.pointer, align 8",
        "  store ptr %backing, ptr %registers.pointer, align 8",
        "  ret void", "}", "",
    ))
    return "\n".join(lines)


def va_list_provider(symbol: str, descriptor: Mapping[str, Any]) -> str:
    operation = descriptor["source_symbol"].removeprefix("llvm.va_")
    if operation == "end":
        return f"""\
define dso_local void @{symbol}(ptr %cursor) {{
entry:
  ret void
}}
"""
    if operation != "copy":
        fail("unsupported standalone va_list provider")
    cursor_type = "{ i32, i32, ptr, ptr }"
    lines = [f"define dso_local void @{symbol}(ptr %destination, ptr %source) {{",
             "entry:"]
    for index, value_type in enumerate(("i32", "i32", "ptr", "ptr")):
        lines.extend(gep(cursor_type, "%source", index, f"source.pointer.{index}"))
        lines.append(f"  %source.value.{index} = load {value_type}, "
                     f"ptr %source.pointer.{index}, align {4 if value_type == 'i32' else 8}")
        lines.extend(gep(cursor_type, "%destination", index,
                         f"destination.pointer.{index}"))
        lines.append(f"  store {value_type} %source.value.{index}, "
                     f"ptr %destination.pointer.{index}, align {4 if value_type == 'i32' else 8}")
    lines.extend(("  ret void", "}", ""))
    return "\n".join(lines)


def emit_provider(provider: Mapping[str, Any],
                  definitions: Mapping[str, Mapping[str, Any]],
                  wide: Mapping[str, Mapping[str, Any]]) -> str:
    descriptor = provider.get("semantic_descriptor")
    if (not isinstance(descriptor, dict) or
            descriptor.get("symbol") != provider["symbol"] or
            descriptor.get("descriptor_identity") not in
            provider.get("descriptor_identities", [])):
        fail(f"canonical provider lacks an exact semantic descriptor: {provider['symbol']}")
    kind = descriptor.get("kind")
    if kind == "canonical-bpf-import" or kind == "canonical-llvm-scalar-component":
        return scalar_provider(provider["symbol"], descriptor)
    if kind == "canonical-llvm-overflow-component":
        return overflow_provider(provider["symbol"], descriptor)
    if kind == "canonical-i128-component":
        return i128_provider(provider["symbol"], descriptor)
    if kind == "typed-indirect-component-portal":
        return indirect_provider(provider["symbol"], descriptor)
    if kind == "typed-variadic-component-frame":
        return variadic_portal(provider["symbol"], descriptor, definitions, wide)
    if kind == "canonical-variadic-cursor":
        return variadic_cursor(provider["symbol"], descriptor, definitions)
    if kind == "canonical-va-list-component":
        return va_list_provider(provider["symbol"], descriptor)
    fail(f"unsupported canonical provider descriptor kind: {kind}")


def linked_definitions(path: pathlib.Path) -> set[str]:
    result = set()
    expression = re.compile(r"^define\s+.*@([A-Za-z_.$][\w.$]*)\(")
    with path.open("r", encoding="utf-8") as source:
        for line in source:
            match = expression.match(line)
            if match:
                result.add(match.group(1))
    return result


def generate(args: argparse.Namespace) -> dict[str, Any]:
    graph_dir = pathlib.Path(args.component_graph).resolve()
    source_dir = pathlib.Path(args.source_closure).resolve()
    output = pathlib.Path(args.output).resolve()
    if not output.parent.is_dir() or output.exists():
        fail("canonical provider output boundary is invalid")
    clang = source_component.tool(args.clang)
    opt = source_component.tool(args.opt)
    graph_manifest, providers = authenticated_graph(graph_dir)
    source_manifest, source_records = target_component_graph.authenticated_source_records(
        source_dir)
    if (graph_manifest["inputs"]["source_closure_manifest_sha256"] !=
            source_component.sha256_file(source_dir / "closure.manifest.json")):
        fail("component graph does not bind the source closure")
    definitions, wide = semantic_sources(source_records)
    canonical = [value for value in providers
                 if value["provider_kind"] == CANONICAL_KIND]
    remaining = [value for value in providers
                 if value["provider_kind"] != CANONICAL_KIND]
    expected = graph_manifest["counts"]["provider_kinds"].get(CANONICAL_KIND)
    if len(canonical) != expected or not canonical:
        fail("canonical provider cardinality differs")
    stage = pathlib.Path(tempfile.mkdtemp(prefix=".target-component-providers-",
                                          dir=output.parent))
    try:
        chunks = [
            "; Deterministically generated canonical tinyconfig providers.\n",
            "source_filename = \"ebpfos-tinyconfig-canonical-providers\"\n",
            "target triple = \"bpf\"\n\n",
            variadic_declarations(canonical, definitions, wide),
        ]
        records = []
        for provider in canonical:
            body = emit_provider(provider, definitions, wide)
            body_sha = source_component.sha256_bytes(body.encode("utf-8"))
            chunks.append(body)
            records.append({
                "id": source_component.stable_id(
                    "tinyconfig-canonical-provider-instance-v1", provider["id"],
                    body_sha),
                "provider_id": provider["id"], "symbol": provider["symbol"],
                "provider_kind": CANONICAL_KIND,
                "semantic_descriptor": provider["semantic_descriptor"],
                "body_sha256": body_sha, "canonical_bpf": True,
                "verifier_admission": "required", "native_fallback": 0,
            })
        ir = stage / "canonical-providers.ll"
        ir.write_text("".join(chunks), encoding="utf-8")
        run([str(opt), "-passes=verify", "-disable-output", str(ir)], stage,
            "canonical provider LLVM verification")
        bpf = stage / "canonical-providers.bpf.o"
        run([str(clang), "-target", "bpf", "-O2", "-g", "-Xclang",
             "-disable-llvm-passes", "-c", "-mllvm",
             f"-bpf-stack-size={args.successor_stack_arena_bytes}",
             str(ir), "-o", str(bpf)], stage,
            "canonical provider BPF code generation")
        parsed = elf_audit.parse_elf(bpf, allow_duplicate_section_names=True)
        definitions_in_object = {
            value["name"] for value in parsed["symbols"]
            if value["name"] and value["section_index"] != whole_image.SHN_UNDEF
            and value["type"] == whole_image.STT_FUNC
        }
        expected_symbols = {value["symbol"] for value in canonical}
        if definitions_in_object != expected_symbols:
            missing = sorted(expected_symbols - definitions_in_object)
            extra = sorted(definitions_in_object - expected_symbols)
            fail("canonical provider ELF definition closure differs: missing=" +
                 ",".join(missing[:10]) + " extra=" + ",".join(extra[:10]))
        undefined = sorted({value["name"] for value in parsed["symbols"]
                            if value["section_index"] == whole_image.SHN_UNDEF and
                            value["name"]})
        whole_definitions = linked_definitions(graph_dir / "successor.whole.ll")
        unknown = sorted(set(undefined) - whole_definitions)
        if unknown:
            fail("canonical providers retain unknown source calls: " +
                 ",".join(unknown[:20]))
        (stage / "canonical-provider-instances.ndjson").write_bytes(
            b"".join(source_component.canonical(value) for value in records))
        artifacts = {}
        for name in ("canonical-providers.ll", "canonical-providers.bpf.o",
                     "canonical-provider-instances.ndjson"):
            path = stage / name
            artifacts[name] = {"file": name, "bytes": path.stat().st_size,
                               "sha256": source_component.sha256_file(path)}
        artifacts["canonical-provider-instances.ndjson"]["records"] = len(records)
        kinds = collections.Counter(
            value["semantic_descriptor"]["kind"] for value in canonical)
        remaining_kinds = collections.Counter(
            value["provider_kind"] for value in remaining)
        manifest = {
            "artifact_kind": "ebpfos-target-canonical-provider-closure",
            "format_version": FORMAT_VERSION,
            "inputs": {
                "generator_sha256": source_component.sha256_file(
                    pathlib.Path(__file__).resolve()),
                "elf_audit_sha256": source_component.sha256_file(
                    pathlib.Path(elf_audit.__file__).resolve()),
                "source_component_sha256": source_component.sha256_file(
                    pathlib.Path(source_component.__file__).resolve()),
                "target_component_graph_sha256": source_component.sha256_file(
                    pathlib.Path(target_component_graph.__file__).resolve()),
                "target_source_closure_sha256": source_component.sha256_file(
                    pathlib.Path(target_source_closure.__file__).resolve()),
                "component_graph_manifest_sha256": source_component.sha256_file(
                    graph_dir / "component-graph.manifest.json"),
                "source_closure_manifest_sha256": source_component.sha256_file(
                    source_dir / "closure.manifest.json"),
                "clang_sha256": source_component.sha256_file(clang),
                "opt_sha256": source_component.sha256_file(opt),
                "successor_stack_arena_bytes": args.successor_stack_arena_bytes,
            },
            "counts": {
                "canonical_providers": len(canonical),
                "canonical_provider_kinds": dict(sorted(kinds.items())),
                "canonical_provider_elf_functions": len(definitions_in_object),
                "canonical_source_calls": len(undefined),
                "remaining_provider_kinds": dict(sorted(remaining_kinds.items())),
                "remaining_providers": len(remaining),
                "unknown": 0, "native_fallback": 0,
            },
            "artifacts": artifacts,
            "canonical_provider_instantiation_complete": True,
            "canonical_provider_llvm_verified": True,
            "canonical_provider_bpf_codegen_complete": True,
            "publication_ready": False,
            "execution_ready": False,
            "boundary": {
                "remaining_providers": "KOperation/assembly/state/linker instantiation required",
                "image_link": "successor-owned loader relocation remains required",
                "verifier_admission": "successor verifier admission remains required",
                "native_fallback": "forbidden",
            },
        }
        (stage / "canonical-provider-closure.manifest.json").write_bytes(
            source_component.canonical(manifest))
        stage.rename(output)
        return manifest
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--component-graph", required=True)
    parser.add_argument("--source-closure", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--clang", default="/usr/bin/clang")
    parser.add_argument("--opt", default="/usr/bin/opt-18")
    parser.add_argument("--successor-stack-arena-bytes", type=int, required=True)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    try:
        args = parse_args(sys.argv[1:] if argv is None else argv)
        if (args.successor_stack_arena_bytes < 512 or
                args.successor_stack_arena_bytes > 32768 or
                args.successor_stack_arena_bytes &
                (args.successor_stack_arena_bytes - 1)):
            fail("successor stack arena size is invalid")
        manifest = generate(args)
    except (ProviderError, target_component_graph.ComponentGraphError,
            target_source_closure.ClosureError, source_component.SourceComponentError,
            elf_audit.ElfAuditError, OSError, UnicodeError,
            json.JSONDecodeError) as error:
        print(f"target-component-providers: {error}", file=sys.stderr)
        return 2
    counts = manifest["counts"]
    print("TARGET_COMPONENT_PROVIDERS_PASS canonical=%d source_calls=%d "
          "remaining=%d unknown=0 native_fallback=0 publication_ready=0 "
          "execution_ready=0" % (
              counts["canonical_providers"], counts["canonical_source_calls"],
              counts["remaining_providers"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
