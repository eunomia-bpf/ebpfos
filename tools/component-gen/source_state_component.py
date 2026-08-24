#!/usr/bin/env python3
"""Lower exact kernel source globals into typed BPF state arenas.

This source/LLVM-first path consumes a real Kbuild translation unit and saved
command.  It derives a scalar/array schema and initializer from LLVM, binds the
bytes to the exact whole-image state entity, and generates one canonical BPF
component-call provider.  It never copies a native address into the component.

The resource profiles are deliberately bounded: a legacy explicit constant
scalar array, or one mutable integer scalar/array discovered by typed
constraints.  Unsupported and ambiguous state shapes fail closed rather than
becoming native or KOperation fallbacks.
"""

from __future__ import annotations

import argparse
import hashlib
import pathlib
import re
import shutil
import struct
import sys
import tempfile
from typing import Any, Mapping, Sequence

import elf_audit
import source_component
import source_component_graph


INPUT_FORMAT_VERSION = 1
FORMAT_VERSION = 2
MUTABLE_INPUT_FORMAT_VERSION = 2
MUTABLE_FORMAT_VERSION = 3
PROGRAM_SECTION = "syscall/ebpfos_source_state_read"
PROGRAM_SYMBOL = "ebpfos_source_state_read"
MUTABLE_PROGRAM_SECTION = "syscall/ebpfos_source_state"
MUTABLE_PROGRAM_SYMBOL = "ebpfos_source_state"
MAP_SYMBOL = "ebpfos_source_state_arena"
CALLER_SECTION = source_component_graph.CALLER_SECTION
CALLER_SYMBOL = source_component_graph.CALLER_SYMBOL
LLVM_ARRAY_RE = re.compile(
    r"^@(?P<name>[A-Za-z_.$][\w.$]*)\s*=\s*(?P<prefix>.*?)"
    r"\b(?P<storage>constant|global)\s+"
    r"\[(?P<count>[1-9][0-9]*) x i(?P<bits>8|16|32|64)\]\s+"
    r"(?P<initializer>zeroinitializer|c\"[^\"]*\"|\[.*\])"
    r"(?:,\s*section\s+\"[^\"]+\")?"
    r"(?:,\s*align\s+(?P<align>[1-9][0-9]*))?(?:,\s*!.*)?$"
)
LLVM_SCALAR_RE = re.compile(
    r"^@(?P<name>[A-Za-z_.$][\w.$]*)\s*=\s*(?P<prefix>.*?)"
    r"\b(?P<storage>constant|global)\s+i(?P<bits>8|16|32|64)\s+"
    r"(?P<initializer>zeroinitializer|-?[0-9]+|0x[0-9A-Fa-f]+)"
    r"(?:,\s*section\s+\"[^\"]+\")?"
    r"(?:,\s*align\s+(?P<align>[1-9][0-9]*))?(?:,\s*!.*)?$"
)
StateError = source_component.SourceComponentError
fail = source_component.fail
canonical = source_component.canonical
sha256_bytes = source_component.sha256_bytes
sha256_file = source_component.sha256_file
stable_id = source_component.stable_id
run = source_component.run
tool = source_component.tool


def exact_keys(value: Mapping[str, Any], expected: set[str], what: str) -> None:
    if set(value) != expected:
        fail(f"{what} has unknown or missing fields")


def validate_spec(value: Mapping[str, Any]) -> str:
    exact_keys(value, {"artifact_kind", "component_id", "format_version",
                       "runtime_vectors", "state_export", "translation_unit"},
               "source state spec")
    if (value["artifact_kind"] != "ebpfos-source-state-component-input" or
            value["format_version"] not in
                {INPUT_FORMAT_VERSION, MUTABLE_INPUT_FORMAT_VERSION} or
            not isinstance(value["component_id"], str) or
            not value["component_id"]):
        fail("source state spec envelope is invalid")
    unit = value["translation_unit"]
    if not isinstance(unit, dict):
        fail("source state translation_unit must be an object")
    exact_keys(unit, {"command", "source"}, "source state translation_unit")
    for name in ("command", "source"):
        path = unit[name]
        if (not isinstance(path, str) or not path or pathlib.Path(path).is_absolute()
                or ".." in pathlib.Path(path).parts):
            fail(f"translation_unit.{name} must be a safe relative path")
    export = value["state_export"]
    if not isinstance(export, dict):
        fail("state_export must be an object")
    if value["format_version"] == INPUT_FORMAT_VERSION:
        if (set(export) != {"global"} or not isinstance(export["global"], str)
                or not export["global"]):
            fail("state_export must select one nonempty global")
        profile = "readonly-explicit-v1"
    else:
        exact_keys(export, {"authority_ceiling", "schema_version", "selection"},
                   "mutable state_export")
        selection = export["selection"]
        if not isinstance(selection, dict):
            fail("mutable state selection must be an object")
        exact_keys(selection, {"alignment", "element_bits", "elements",
                               "mutability", "shape"},
                   "mutable state selection")
        if (selection["shape"] != "integer-scalar-or-array" or
                selection["mutability"] != "mutable" or
                selection["element_bits"] not in (8, 16, 32, 64) or
                not isinstance(selection["elements"], int) or
                not 1 <= selection["elements"] <= 65536 or
                not isinstance(selection["alignment"], int) or
                selection["alignment"] <= 0 or
                selection["alignment"] & (selection["alignment"] - 1)):
            fail("mutable state selection is invalid")
        if (export["schema_version"] != 1 or
                export["authority_ceiling"] != ["state.read", "state.write"]):
            fail("mutable state authority/schema profile is invalid")
        profile = "mutable-discovered-v1"
    vectors = value["runtime_vectors"]
    if not isinstance(vectors, list) or not vectors:
        fail("source state runtime vectors must be nonempty")
    if profile == "readonly-explicit-v1":
        malformed = any(not isinstance(item, dict) or
                        set(item) != {"expected", "index"} or
                        not isinstance(item["index"], int) or item["index"] < 0 or
                        not isinstance(item["expected"], int) or item["expected"] < 0
                        for item in vectors)
    else:
        malformed = any(not isinstance(item, dict) or
                        set(item) not in ({"expected", "index", "operation"},
                                          {"expected", "index", "operation", "value"}) or
                        item.get("operation") not in ("read", "write-read") or
                        (item.get("operation") == "write-read") != ("value" in item) or
                        not isinstance(item.get("index"), int) or item["index"] < 0 or
                        not isinstance(item.get("expected"), int) or item["expected"] < 0 or
                        ("value" in item and
                         (not isinstance(item["value"], int) or item["value"] < 0))
                        for item in vectors)
    if malformed:
        fail("source state runtime vector is malformed")
    return profile


def regular_under(base: pathlib.Path, relative: str, what: str) -> pathlib.Path:
    path = base / relative
    if not path.is_file() or path.is_symlink():
        fail(f"{what} must be a regular non-symlink file: {path}")
    path = path.resolve()
    try:
        path.relative_to(base)
    except ValueError:
        fail(f"{what} escapes its declared root")
    return path


def llvm_string(value: str) -> bytes:
    result = bytearray()
    index = 0
    while index < len(value):
        if value[index] != "\\":
            code = ord(value[index])
            if code > 0x7f:
                fail("LLVM c-string contains a non-ASCII literal")
            result.append(code)
            index += 1
            continue
        if index + 1 < len(value) and value[index + 1] == "\\":
            result.append(ord("\\"))
            index += 2
            continue
        if index + 2 >= len(value) or not re.fullmatch(
                r"[0-9A-Fa-f]{2}", value[index + 1:index + 3]):
            fail("LLVM c-string contains a non-canonical escape")
        result.append(int(value[index + 1:index + 3], 16))
        index += 3
    return bytes(result)


def llvm_integer_state(line: str) -> dict[str, Any] | None:
    scalar = LLVM_SCALAR_RE.match(line)
    match = LLVM_ARRAY_RE.match(line) or scalar
    if not match:
        return None
    wanted = match.group("name")
    if " external " in f" {match.group('prefix')} ":
        fail(f"selected LLVM state is only a declaration: {wanted}")
    count = int(match.groupdict().get("count") or 1)
    bits = int(match.group("bits"))
    width = bits // 8
    if count > 65536 or count * width > 65536:
        fail("source state arena exceeds the bounded component resource profile")
    initializer = match.group("initializer")
    if initializer == "zeroinitializer":
        image = bytes(count * width)
    elif scalar is not None:
        number = int(initializer, 0) & ((1 << bits) - 1)
        image = number.to_bytes(width, "little")
    elif initializer.startswith('c"'):
        if bits != 8:
            fail("LLVM c-string initializer is only valid for i8 state")
        image = llvm_string(initializer[2:-1])
    else:
        values = source_component.split_arguments(initializer[1:-1])
        if len(values) != count:
            fail("LLVM scalar-array initializer cardinality differs")
        image_parts = []
        pattern = re.compile(rf"^i{bits}\s+(-?[0-9]+|0x[0-9A-Fa-f]+)$")
        for item in values:
            value = pattern.fullmatch(item)
            if value is None:
                fail("LLVM scalar-array initializer is not a constant integer")
            number = int(value.group(1), 0) & ((1 << bits) - 1)
            image_parts.append(number.to_bytes(width, "little"))
        image = b"".join(image_parts)
    if len(image) != count * width:
        fail("LLVM scalar-array initializer byte size differs")
    alignment = int(match.group("align") or width)
    if alignment & (alignment - 1) or alignment < width:
        fail("LLVM scalar-array alignment is invalid")
    return {
        "name": wanted, "element_bits": bits, "element_bytes": width,
        "elements": count, "bytes": len(image), "alignment": alignment,
        "mutability": "readonly" if match.group("storage") == "constant" else "mutable",
        "shape": "integer-scalar" if scalar is not None else "integer-array",
        "initializer_sha256": sha256_bytes(image), "image": image,
        "ir_sha256": sha256_bytes((line + "\n").encode("utf-8")),
    }


def selected_state(ir: str, export: Mapping[str, Any], profile: str) -> dict[str, Any]:
    states = [value for line in ir.splitlines()
              if (value := llvm_integer_state(line)) is not None]
    if profile == "readonly-explicit-v1":
        name = export["global"]
        matches = [item for item in states if item["name"] == name and
                   item["mutability"] == "readonly"]
    else:
        selection = export["selection"]
        matches = [item for item in states
                   if item["mutability"] == selection["mutability"] and
                   item["element_bits"] == selection["element_bits"] and
                   item["elements"] == selection["elements"] and
                   item["alignment"] == selection["alignment"]]
        name = "typed discovery"
    if len(matches) != 1:
        fail(f"selected LLVM integer state is not uniquely defined: {name}")
    return matches[0]


def method_id(component_id: str, state: Mapping[str, Any], operation: str) -> int:
    return int.from_bytes(hashlib.sha256(
        b"ebpfos-source-state-method-v1\0" + operation.encode("ascii") + b"\0" +
        component_id.encode("utf-8") + b"\0" + state["name"].encode("utf-8") +
        b"\0" + struct.pack("<II", state["element_bits"], state["elements"])
    ).digest()[:4], "little") or 1


def interface(component_id: str, state: Mapping[str, Any]) -> dict[str, Any]:
    if state["mutability"] == "readonly":
        read = int.from_bytes(hashlib.sha256(
            b"ebpfos-source-state-read-v1\0" + component_id.encode("utf-8") + b"\0" +
            state["name"].encode("utf-8") + b"\0" +
            struct.pack("<II", state["element_bits"], state["elements"])
        ).digest()[:4], "little") or 1
        methods = [{"input_bytes": 8, "method_id": read, "output_bytes": 8,
                    "signature": {"arguments": ["u64-index"],
                                  "return": f"u{state['element_bits']}"}}]
        argument_encoding = "little-endian-u64-index"
    else:
        read = method_id(component_id, state, "read")
        methods = [{"input_bytes": 8, "method_id": read, "operation": "read",
                    "output_bytes": 8,
                    "signature": {"arguments": ["u64-index"],
                                  "return": f"u{state['element_bits']}"}}]
        methods.append({"input_bytes": 16,
                        "method_id": method_id(component_id, state, "write"),
                        "operation": "write", "output_bytes": 8,
                        "signature": {"arguments": ["u64-index",
                                                      f"u{state['element_bits']}"],
                                      "return": f"u{state['element_bits']}"}})
        argument_encoding = "little-endian-u64-fields"
    schema = {
        "abi": "ebpfos-component-call-frame-v1",
        "argument_encoding": argument_encoding,
        "context_size": 304,
        "methods": methods,
        "result_encoding": "little-endian-zero-extended-u64",
    }
    digest = sha256_bytes(canonical(schema))
    identity = hashlib.sha256(
        b"ebpfos-source-state-component-id-v1\0" + component_id.encode() + b"\0" +
        bytes.fromhex(digest[7:])
    ).digest()
    return {**schema, "interface_sha256": digest,
            "provider_type_id": int.from_bytes(identity[:8], "little") or 1,
            "runtime_schema_u64": int.from_bytes(identity[8:16], "little") or 1}


def provider_source(state: Mapping[str, Any], methods: Sequence[Mapping[str, Any]],
                    section: str, symbol: str) -> str:
    width = state["element_bytes"]
    load = "\n".join(
        f"\tvalue |= (unsigned long long)arena->bytes[offset + {index}U] << {index * 8}U;"
        for index in range(width)
    )
    write = ""
    method_guard = (f"frame->method_id != {methods[0]['method_id']}U" if len(methods) == 1
                    else f"frame->method_id != {methods[0]['method_id']}U && "
                         f"frame->method_id != {methods[1]['method_id']}U")
    input_guard = f"frame->input_size != 8U"
    if len(methods) == 2:
        input_guard = (f"((frame->method_id == {methods[0]['method_id']}U && "
                       "frame->input_size != 8U) || "
                       f"(frame->method_id == {methods[1]['method_id']}U && "
                       "frame->input_size != 16U))")
        stores = "\n".join(
            f"\tarena->bytes[offset + {index}U] = (u8)(value >> {index * 8}U);"
            for index in range(width)
        )
        write = f"""
 if (frame->method_id == {methods[1]['method_id']}U) {{
  __builtin_memcpy(&value, frame->input + 8U, 8U);
{stores}
 }} else {{
{load}
 }}"""
    else:
        write = load
    arena_qualifier = "" if state["mutability"] == "mutable" else "const "
    provenance = ("an exact LLVM constant scalar array" if
                  state["mutability"] == "readonly" else "exact typed LLVM mutable state")
    return f"""/* Generated from {provenance}. */
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
#define __type(name, value) typeof(value) *name
typedef unsigned char u8; typedef unsigned int u32; typedef unsigned long long u64;
struct ebpfos_component_call_frame {{ u32 version, flags; u64 method_id, object_id, epoch;
 u32 input_size, output_capacity; u8 input[128]; int status; u32 output_size; u8 output[128]; }};
struct ebpfos_source_state_arena_value {{ u8 bytes[{state['bytes']}]; }};
_Static_assert(sizeof(struct ebpfos_component_call_frame) == 304, "component frame drift");
struct {{ __uint(type, 2); __uint(max_entries, 1); __type(key, u32);
 __type(value, struct ebpfos_source_state_arena_value); }} {MAP_SYMBOL} SEC(".maps");
static void *(*const map_lookup)(const void *, const void *) = (void *)1;
SEC("{section}")
int {symbol}(struct ebpfos_component_call_frame *frame)
{{
 {arena_qualifier}struct ebpfos_source_state_arena_value *arena; u64 index, value = 0, offset; u32 key = 0;
 if (frame->version != 1U || frame->flags || {method_guard} ||
     {input_guard} || frame->output_capacity < 8U) return -22;
 __builtin_memcpy(&index, frame->input, 8U);
 if (index >= {state['elements']}ULL) return -34;
 offset = index * {width}ULL;
 arena = map_lookup(&{MAP_SYMBOL}, &key);
 if (!arena) return -2;
{write}
 frame->status = 0; frame->output_size = 8U;
 __builtin_memcpy(frame->output, &value, 8U);
 return 0;
}}
char LICENSE[] SEC("license") = "GPL";
"""


def caller_interface(component_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
    function = {
        "name": "read_index", "return_type": "i64", "argument_types": ["i64"],
    }
    function["dispatch_slot"] = source_component.dispatch_slot(component_id, function)
    return function, source_component.call_interface(component_id, [function])


def audit_program(path: pathlib.Path, bpftool: pathlib.Path,
                  root: pathlib.Path, state: Mapping[str, Any], section: str,
                  symbol: str) -> dict[str, Any]:
    effects = ["map.lookup", "state.read"]
    if state["mutability"] == "mutable":
        effects.append("state.write")
    provider = {
        "name": "generated-source-state-provider",
        "program": {"section": section, "symbol": symbol},
        "maps": [{"key_size": 4, "max_entries": 1, "symbol": MAP_SYMBOL,
                  "type_id": 2, "value_size": state["bytes"]}],
        "allowed_helpers": [{"count": 1, "id": 1}],
        "derived_effects": effects,
        "max_static_instructions": 4096,
    }
    context = {"name": "ebpfos_component_call_frame", "size": 304,
               "fields": [{"name": name, "offset": offset} for name, offset in (
                   ("version", 0), ("flags", 4), ("method_id", 8),
                   ("object_id", 16), ("epoch", 24), ("input_size", 32),
                   ("output_capacity", 36), ("input", 40), ("status", 168),
                   ("output_size", 172), ("output", 176))]}
    return elf_audit.audit_bpf_object(path, provider, context, bpftool, root)


def build(args: argparse.Namespace, output: pathlib.Path) -> dict[str, Any]:
    root = pathlib.Path(args.root).resolve()
    kernel = pathlib.Path(args.kernel).resolve()
    kernel_out = pathlib.Path(args.kernel_out).resolve()
    spec_path = pathlib.Path(args.spec)
    inventory = pathlib.Path(args.inventory)
    if (not spec_path.is_file() or spec_path.is_symlink() or
            not inventory.is_file() or inventory.is_symlink()):
        fail("source state spec and inventory must be regular non-symlink files")
    spec_path = spec_path.resolve()
    inventory = inventory.resolve()
    spec = source_component.strict_object(spec_path)
    profile = validate_spec(spec)
    source = regular_under(kernel, spec["translation_unit"]["source"], "source")
    command = regular_under(kernel_out, spec["translation_unit"]["command"],
                            "Kbuild command")
    vmlinux = regular_under(kernel_out, "vmlinux", "kernel vmlinux")
    clang = tool(args.clang)
    bpftool = tool(args.bpftool)
    flags, context = source_component.parse_saved_command(command, source, kernel_out)
    stage = pathlib.Path(tempfile.mkdtemp(prefix=".source-state-", dir=output.parent))
    try:
        native_ir = stage / "source.native.ll"
        run([str(clang), "-target", "x86_64-linux-gnu", "-O2", "-g", *flags,
             "-ffile-prefix-map=" + str(root) + "=/ebpfos",
             "-fdebug-compilation-dir=/ebpfos-source-stage", "-S", "-emit-llvm",
             str(source), "-o", str(native_ir)], kernel_out,
            "exact source state LLVM build")
        state = selected_state(native_ir.read_text(encoding="utf-8"),
                               spec["state_export"], profile)
        for vector in spec["runtime_vectors"]:
            if (vector["index"] >= state["elements"] or
                    vector["expected"] >= 1 << state["element_bits"] or
                    vector.get("value", 0) >= 1 << state["element_bits"]):
                fail("source state runtime vector exceeds the derived schema")
            start = vector["index"] * state["element_bytes"]
            actual = int.from_bytes(state["image"][start:start + state["element_bytes"]],
                                    "little")
            expected = (vector["value"] if vector.get("operation") == "write-read"
                        else actual)
            if expected != vector["expected"]:
                fail("source state runtime vector differs from LLVM initializer")
        identity = source_component.inventory_identity(inventory, vmlinux)
        binding = source_component_graph.indexed_inventory_bindings(
            inventory, [{"name": state["name"]}], identity["vmlinux_sha256"],
            frozenset({1}), profile == "mutable-discovered-v1",
        )[state["name"]]
        if binding["size"] != state["bytes"]:
            fail("source LLVM state size differs from exact whole-image entity")
        if binding["entity_sha256"] != state["initializer_sha256"]:
            fail("source LLVM state bytes differ from exact whole-image entity")
        if profile == "mutable-discovered-v1" and binding["aliases"] != [state["name"]]:
            fail("mutable source state has an unmodelled alias")
        call = interface(spec["component_id"], state)
        role_type = source_component_graph.graph_role(spec["component_id"], call)
        caller_id = spec["component_id"] + ".generated-reader"
        caller_function, caller_call = caller_interface(caller_id)
        program_section = (MUTABLE_PROGRAM_SECTION if profile == "mutable-discovered-v1"
                           else PROGRAM_SECTION)
        program_symbol = (MUTABLE_PROGRAM_SYMBOL if profile == "mutable-discovered-v1"
                          else PROGRAM_SYMBOL)
        generated = stage / "source-state.bpf.c"
        generated.write_text(provider_source(state, call["methods"], program_section,
                                               program_symbol),
                             encoding="ascii")
        object_path = stage / "source-state.bpf.o"
        run([str(clang), "-target", "bpf", "-O2", "-g",
             "-fdebug-compilation-dir=/ebpfos-source-stage", "-c", generated.name,
             "-o", object_path.name], stage, "canonical source state BPF build")
        program = audit_program(object_path, bpftool, root, state, program_section,
                                program_symbol)
        generated_caller = stage / "caller.c"
        generated_caller.write_text(source_component_graph.caller_source(
            caller_function, caller_call["methods"][0]["method_id"],
            call["methods"][0]["method_id"], role_type, None,
        ), encoding="ascii")
        caller_object = stage / "caller.bpf.o"
        run([str(clang), "-target", "bpf", "-O2", "-g",
             "-fdebug-compilation-dir=/ebpfos-source-stage", "-c",
             generated_caller.name, "-o", caller_object.name], stage,
            "generated source state portal caller build")
        caller_program = source_component_graph.program_record(
            caller_object, CALLER_SECTION,
            {source_component_graph.IMPORT_MAP, source_component_graph.PORTAL_KFUNC},
        )
        arena = state.pop("image")
        (stage / "state-arena.bin").write_bytes(arena)
        capabilities = ["state.read"]
        effects = ["map.lookup", "state.read"]
        lowering = "source-llvm-typed-readonly-arena-v1"
        if profile == "readonly-explicit-v1":
            state_schema = {
                "access": "read-indexed-scalar", "alignment": state["alignment"],
                "element_bits": state["element_bits"], "elements": state["elements"],
                "global": state["name"],
                "initializer_sha256": state["initializer_sha256"],
                "map": {"flags": ["frozen-before-load", "readonly-program",
                                   "exclusive-program-owner"],
                        "key_bytes": 4, "max_entries": 1, "symbol": MAP_SYMBOL,
                        "type": "array", "value_bytes": state["bytes"]},
                "schema_sha256": stable_id("source-state-schema-v1", state["name"],
                                            state["element_bits"], state["elements"],
                                            state["alignment"],
                                            state["initializer_sha256"]),
            }
        else:
            capabilities.append("state.write")
            effects.append("state.write")
            lowering = "source-llvm-typed-mutable-arena-v1"
            state_schema = {
                "access": "read-write-indexed-scalar",
                "alignment": state["alignment"], "aliases": binding["aliases"],
                "byte_order": "little-endian", "bytes": state["bytes"],
                "element_bits": state["element_bits"], "elements": state["elements"],
                "global": state["name"],
                "initializer_sha256": state["initializer_sha256"],
                "migration": {"abstraction": "byte-exact-typed-array-v1",
                              "authority_rule":
                                  "target-subset-source-or-explicit-grant",
                              "compatibility": ["type", "size", "alignment", "version"],
                              "precommit_failure": "source-unchanged-target-burned",
                              "publication": "single-component-graph-epoch",
                              "rollback": "source-remains-reachable"},
                "mutability": state["mutability"],
                "map": {"flags": ["frozen-before-load", "mutable-program",
                                   "exclusive-program-owner"],
                        "key_bytes": 4, "max_entries": 1, "symbol": MAP_SYMBOL,
                        "type": "array", "value_bytes": state["bytes"]},
                "schema_version": spec["state_export"]["schema_version"],
                "type": {"element_bits": state["element_bits"],
                         "elements": state["elements"], "kind": state["shape"],
                         "signed": False},
            }
            state_schema["schema_sha256"] = sha256_bytes(canonical(state_schema))
        exports = [{"method_id": call["methods"][0]["method_id"],
                    "name": state["name"],
                    "signature": call["methods"][0]["signature"]}]
        if profile == "mutable-discovered-v1":
            exports = [{"method_id": method["method_id"],
                        "name": f"{state['name']}.{method['operation']}",
                        "operation": method["operation"],
                        "signature": method["signature"]}
                       for method in call["methods"]]
        contract = {
            "artifact_kind": "ebpfos-generated-component-contract",
            "authority": {"native_fallback": "forbidden"},
            "capabilities": capabilities, "component_id": spec["component_id"],
            "dispatch": {"component_call": {**call, "program": program_symbol,
                                                "section": program_section},
                         "kind": "generated-executor-root-provider"},
            "effects": effects, "exports": exports,
            "format_version": 1, "implementation": "canonical-bpf",
            "imports": [], "state_schema": [state_schema],
        }
        contract_bytes = canonical(contract)
        (stage / "contract.json").write_bytes(contract_bytes)
        import_binding = {
            "capabilities": ["state.read"], "classification": "generated-import",
            "contract_sha256": sha256_bytes(contract_bytes),
            "effects": ["map.lookup", "state.read"],
            "interface_sha256": call["interface_sha256"],
            "method_id": call["methods"][0]["method_id"],
            "provider_component_id": spec["component_id"],
            "provider_type_id": call["provider_type_id"],
            "role_type": role_type,
            "runtime_schema_u64": call["runtime_schema_u64"],
            "symbol": state["name"],
        }
        caller_contract = {
            "artifact_kind": "ebpfos-generated-component-contract",
            "authority": {"native_fallback": "forbidden"},
            "capabilities": ["state.read"], "component_id": caller_id,
            "dispatch": {"component_call": {**caller_call,
                                                "program": CALLER_SYMBOL,
                                                "section": CALLER_SECTION},
                         "kind": "generated-synchronous-import-portal"},
            "effects": ["map.lookup", "state.read"],
            "exports": [{"method_id": caller_call["methods"][0]["method_id"],
                           "name": caller_function["name"],
                           "signature": caller_call["methods"][0]["signature"]}],
            "format_version": 1, "implementation": "canonical-bpf",
            "imports": [import_binding], "state_schema": [],
        }
        (stage / "caller.contract.json").write_bytes(canonical(caller_contract))
        classifications = [{
            "classification": "canonical-bpf", "entity_id": binding["entity_id"],
            "entity_sha256": binding["entity_sha256"], "global": state["name"],
            "ir_sha256": state["ir_sha256"], "kind": "state",
            "lowering": lowering,
            "source_image_sha256": binding["source_image_sha256"],
            "state_schema_sha256": state_schema["schema_sha256"],
        }]
        (stage / "classifications.ndjson").write_bytes(
            b"".join(canonical(item) for item in classifications)
        )
        if profile == "readonly-explicit-v1":
            method_header: list[str] = []
            vector_header = [
                "struct ebpfos_source_state_vector { unsigned long long index, expected; };"
            ]
            vector_rows = [
                f"\t{{ .index = {item['index']}ULL, .expected = {item['expected']}ULL }},"
                for item in spec["runtime_vectors"]
            ]
        else:
            method_header = [
                f"#define EBPFOS_SOURCE_STATE_METHOD_COUNT {len(call['methods'])}U",
                f"#define EBPFOS_SOURCE_STATE_WRITE_METHOD {call['methods'][1]['method_id']}U",
            ]
            vector_header = [
                "#define EBPFOS_SOURCE_STATE_VECTOR_READ 1U",
                "#define EBPFOS_SOURCE_STATE_VECTOR_WRITE_READ 2U",
                "struct ebpfos_source_state_vector { unsigned long long index, value, expected; unsigned int operation; };",
            ]
            vector_rows = [
                (f"\t{{ .index = {item['index']}ULL, .value = "
                 f"{item.get('value', 0)}ULL, .expected = {item['expected']}ULL, "
                 f".operation = {2 if item.get('operation') == 'write-read' else 1}U }} ,")
                for item in spec["runtime_vectors"]
            ]
        header = "\n".join((
            "/* Deterministically generated by source_state_component.py. */",
            "#ifndef EBPFOS_SOURCE_STATE_GENERATED_H",
            "#define EBPFOS_SOURCE_STATE_GENERATED_H",
            f'#define EBPFOS_SOURCE_STATE_COMPONENT_ID "{spec["component_id"]}"',
            f'#define EBPFOS_SOURCE_STATE_OBJECT "source-state.bpf.o"',
            f'#define EBPFOS_SOURCE_STATE_SECTION "{program_section}"',
            f'#define EBPFOS_SOURCE_STATE_MAP_SYMBOL "{MAP_SYMBOL}"',
            f'#define EBPFOS_SOURCE_STATE_CALLER_OBJECT "caller.bpf.o"',
            f'#define EBPFOS_SOURCE_STATE_CALLER_SECTION "{CALLER_SECTION}"',
            f"#define EBPFOS_SOURCE_STATE_CALLER_METHOD {caller_call['methods'][0]['method_id']}U",
            f"#define EBPFOS_SOURCE_STATE_ROLE_TYPE 0x{role_type:016x}ULL",
            f"#define EBPFOS_SOURCE_STATE_METHOD {call['methods'][0]['method_id']}U",
            *method_header,
            f"#define EBPFOS_SOURCE_STATE_VECTOR_COUNT {len(spec['runtime_vectors'])}U",
            f"#define EBPFOS_SOURCE_STATE_ELEMENTS {state['elements']}U",
            f"#define EBPFOS_SOURCE_STATE_ELEMENT_BITS {state['element_bits']}U",
            f"#define EBPFOS_SOURCE_STATE_BYTES {state['bytes']}U",
            f'#define EBPFOS_SOURCE_STATE_INITIAL_SHA256 "{state["initializer_sha256"]}"',
            f'#define EBPFOS_SOURCE_STATE_INTERFACE_SHA256 "{call["interface_sha256"]}"',
            f'#define EBPFOS_SOURCE_STATE_ELF_SHA256 "{program["elf_sha256"]}"',
            f'#define EBPFOS_SOURCE_STATE_LOAD_IMAGE_SHA256 "{program["load_image_sha256"]}"',
            f'#define EBPFOS_SOURCE_STATE_CALLER_ELF_SHA256 "{caller_program["elf_sha256"]}"',
            *vector_header,
            "static const struct ebpfos_source_state_vector ebpfos_source_state_vectors[] = {",
            *vector_rows, "};",
            "#endif", "",
        ))
        (stage / "source-state.generated.h").write_text(header, encoding="ascii")
        artifact_names = ("caller.bpf.o", "caller.c", "caller.contract.json",
                          "classifications.ndjson", "contract.json", "source.native.ll",
                          "source-state.bpf.c", "source-state.bpf.o", "state-arena.bin",
                          "source-state.generated.h")
        artifacts = {name: {"bytes": (stage / name).stat().st_size,
                            "sha256": sha256_file(stage / name)}
                     for name in artifact_names}
        manifest = {
            "artifact_kind": "ebpfos-source-state-component-package",
            "artifacts": artifacts, "component_id": spec["component_id"],
            "boundary": {"hot_replacement_claim": False,
                         "mutable_state": ("typed-arena-lowered" if
                                           profile == "mutable-discovered-v1"
                                           else "not-lowered"),
                         "native_fallback": 0, "remaining_tu_entities_closed": False,
                         "roles_closed": 0, "whole_tu_claim": False,
                         "x86_instruction_lifter": "audit-only-not-used"},
            "caller": {"component_id": caller_id, "contract": caller_contract,
                       "interface": caller_call, "program": caller_program},
            "counts": {"canonical_bpf_programs": 2, "generated_imports": 1,
                       "selected_globals": 1, "state_arenas": 1, "unknown": 0},
            "format_version": (MUTABLE_FORMAT_VERSION if
                               profile == "mutable-discovered-v1" else FORMAT_VERSION),
            "inputs": {"command": str(command.relative_to(kernel_out)),
                       "command_sha256": sha256_file(command),
                       "inventory_entity": binding,
                       "kernel_vmlinux_sha256": identity["vmlinux_sha256"],
                       "source": str(source.relative_to(kernel)),
                       "source_sha256": sha256_file(source),
                       "spec_sha256": sha256_file(spec_path),
                       "whole_image_manifest_sha256":
                           identity["manifest_sha256"]},
            "import": import_binding, "interface": call, "kbuild_context": context,
            "program": program, "runtime_vectors": spec["runtime_vectors"],
            "role_type": role_type, "state_schema": state_schema,
        }
        if profile == "mutable-discovered-v1":
            manifest["profile"] = profile
        (stage / "source-state.manifest.json").write_bytes(canonical(manifest))
        if output.exists():
            fail(f"output already exists: {output}")
        stage.rename(output)
        return manifest
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def verify(args: argparse.Namespace) -> dict[str, Any]:
    output = pathlib.Path(args.output).resolve()
    manifest_path = output / "source-state.manifest.json"
    manifest = source_component.strict_object(manifest_path)
    if manifest_path.read_bytes() != canonical(manifest):
        fail("source state manifest is not canonical")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, dict) or not artifacts:
        fail("source state artifact index is absent")
    expected_files = {"source-state.manifest.json", *artifacts}
    entries = list(output.iterdir())
    if ({item.name for item in entries} != expected_files or
            any(not item.is_file() or item.is_symlink() for item in entries)):
        fail("source state package file closure differs")
    for name, record in artifacts.items():
        if (not isinstance(name, str) or not name or "/" in name or
                not isinstance(record, dict) or set(record) != {"bytes", "sha256"}):
            fail("source state artifact index is malformed")
        path = output / name
        if (record["bytes"] != path.stat().st_size or
                record["sha256"] != sha256_file(path)):
            fail(f"source state recorded artifact mismatch: {name}")
    temporary = pathlib.Path(tempfile.mkdtemp(prefix="source-state-verify-"))
    rebuilt = temporary / "package"
    try:
        expected = build(args, rebuilt)
        actual_names = {item.name for item in output.iterdir()}
        expected_names = {item.name for item in rebuilt.iterdir()}
        if actual_names != expected_names:
            fail("source state package file closure differs")
        for name in expected_names:
            if (output / name).read_bytes() != (rebuilt / name).read_bytes():
                fail(f"source state artifact mismatch: {name}")
        if expected != manifest:
            fail("source state manifest differs from exact rebuild")
        return manifest
    finally:
        shutil.rmtree(temporary, ignore_errors=True)


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("generate", "verify"))
    parser.add_argument("--root", required=True)
    parser.add_argument("--kernel", required=True)
    parser.add_argument("--kernel-out", required=True)
    parser.add_argument("--spec", required=True)
    parser.add_argument("--inventory", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--clang", default="clang")
    parser.add_argument("--bpftool", default="bpftool")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        result = build(args, pathlib.Path(args.output).resolve()) \
            if args.command == "generate" else verify(args)
    except (StateError, elf_audit.ElfAuditError) as exc:
        print(f"source-state-component: {exc}", file=sys.stderr)
        return 2
    print("SOURCE_STATE_COMPONENT_%s_PASS component=%s globals=1 arenas=1 "
          "canonical_bpf=1 unknown=0 elements=%d element_bits=%d state_sha256=%s "
          "native_fallback=0 whole_tu_claim=NOT_MADE hot_replacement_claim=NOT_MADE" %
          (args.command.upper(), result["component_id"],
           result["state_schema"]["elements"],
           result["state_schema"]["element_bits"],
           result["state_schema"]["initializer_sha256"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
