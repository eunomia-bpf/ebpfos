#!/usr/bin/env python3
"""Compile an exact multi-TU scalar closure into canonical eBPF components.

The input names source roots, not imports.  The compiler discovers the caller's
external edge in extracted LLVM, resolves it against the provider export, and
lowers the edge to the generic executor-root portal.  No native address or
unresolved provider relocation is retained in the caller ELF.

The lowering accepts one exact scalar import.  Tail wrappers may be collapsed;
otherwise the extracted caller is linked with an inlined typed-portal shim so
LLVM, the upstream verifier, and the JIT retain and execute its continuation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import mmap
import pathlib
import re
import shutil
import sys
import tempfile
from typing import Any, Mapping, Sequence

import elf_audit
import source_component


FORMAT_VERSION = 1
PROVIDER_SECTION = "syscall/ebpfos_source_graph_provider"
PROVIDER_SYMBOL = "ebpfos_source_graph_provider"
CALLER_SECTION = "syscall/ebpfos_source_graph_caller"
CALLER_SYMBOL = "ebpfos_source_graph_caller"
IMPORT_MAP = "ebpfos_executor_import_manifest"
PORTAL_KFUNC = "bpf_ebpfos_executor_root_call"
BPF_DATA_LAYOUT = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
LLVM_DECLARE_RE = re.compile(
    r"^declare(?:\s+[^@]+)?\s+(?P<ret>i(?:8|16|32|64))\s+"
    r"@(?P<name>[A-Za-z_.$][\w.$]*)\((?P<args>.*)\)"
)
LLVM_SCALAR_CALL_RE = re.compile(
    r"^\s*(?P<result>%[-\w.]+)\s*=\s*(?:tail\s+)?call\s+"
    r"(?P<ret>i(?:8|16|32|64))\s+@(?P<callee>[A-Za-z_.$][\w.$]*)"
    r"\((?P<args>.*)\)(?:\s+#[0-9]+)?(?:,.*)?$"
)
LLVM_RET_RE = re.compile(r"^\s*ret\s+(?P<type>i(?:8|16|32|64))\s+(?P<value>%[-\w.]+)")
LLVM_VALUE_RE = re.compile(r"(?P<type>i(?:8|16|32|64))(?:\s+[^,]*?)?\s+(?P<value>%[-\w.]+)$")
SHA_RE = re.compile(r"^sha256:[0-9a-f]{64}$")


GraphError = source_component.SourceComponentError
fail = source_component.fail
canonical = source_component.canonical
sha256_file = source_component.sha256_file
sha256_bytes = source_component.sha256_bytes
stable_id = source_component.stable_id
run = source_component.run
tool = source_component.tool


def exact_keys(value: Mapping[str, Any], expected: set[str], what: str) -> None:
    if set(value) != expected:
        fail(f"{what} has unknown or missing fields")


def validate_unit(value: object, what: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        fail(f"{what} must be an object")
    exact_keys(value, {"component_id", "export", "translation_unit"}, what)
    if (not isinstance(value["component_id"], str) or not value["component_id"] or
            not isinstance(value["export"], str) or not value["export"]):
        fail(f"{what} identity must be nonempty")
    unit = value["translation_unit"]
    if not isinstance(unit, dict):
        fail(f"{what}.translation_unit must be an object")
    exact_keys(unit, {"command", "source"}, f"{what}.translation_unit")
    for name in ("command", "source"):
        path = unit[name]
        if (not isinstance(path, str) or not path or pathlib.Path(path).is_absolute()
                or ".." in pathlib.Path(path).parts):
            fail(f"{what}.translation_unit.{name} must be a safe relative path")
    return value


def validate_spec(value: Mapping[str, Any]) -> None:
    exact_keys(value, {"artifact_kind", "caller", "format_version", "graph_id",
                       "provider", "runtime_vectors"}, "source graph spec")
    if (value["artifact_kind"] != "ebpfos-source-component-graph-input" or
            value["format_version"] != FORMAT_VERSION or
            not isinstance(value["graph_id"], str) or not value["graph_id"]):
        fail("source graph spec envelope is invalid")
    provider = validate_unit(value["provider"], "provider")
    caller = validate_unit(value["caller"], "caller")
    if provider["component_id"] == caller["component_id"]:
        fail("source graph components must have distinct identities")
    vectors = value["runtime_vectors"]
    if not isinstance(vectors, list) or not vectors:
        fail("source graph runtime_vectors must be nonempty oracle data")
    for vector in vectors:
        if (not isinstance(vector, dict) or set(vector) != {"args", "expected"}
                or not isinstance(vector["args"], list)
                or not all(isinstance(item, int) and 0 <= item < 1 << 64
                           for item in vector["args"])
                or not isinstance(vector["expected"], int)
                or not 0 <= vector["expected"] < 1 << 64):
            fail("source graph runtime vector is malformed")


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


def selected_signature(ir: str, name: str) -> dict[str, Any]:
    matches = [match for line in ir.splitlines()
               if (match := source_component.LLVM_DEFINE_RE.match(line))
               and match.group("name") == name]
    if len(matches) != 1:
        fail(f"selected LLVM export is not uniquely defined: {name}")
    match = matches[0]
    head_types = source_component.LLVM_TYPE_RE.findall(match.group("head"))
    if not head_types or head_types[-1] not in source_component.SCALAR_TYPES:
        fail(f"selected export has unsupported return type: {name}")
    arguments = [source_component.scalar_type(item, f"argument of {name}")
                 for item in source_component.split_arguments(match.group("args"))]
    values = []
    for item in source_component.split_arguments(match.group("args")):
        value = re.search(r"(%[-\w.]+)(?:\s*,?\s*)$", item)
        if value is None:
            fail(f"selected export argument lacks an LLVM SSA identity: {name}")
        values.append(value.group(1))
    if len(arguments) > 6:
        fail(f"selected export exceeds scalar argument limit: {name}")
    return {"name": name, "return_type": head_types[-1],
            "argument_types": arguments, "argument_values": values}


def extract_function(native_ir: pathlib.Path, name: str, output: pathlib.Path,
                     llvm_extract: pathlib.Path) -> str:
    if native_ir.parent != output.parent:
        fail("LLVM extraction inputs must share one owner-controlled stage")
    run([str(llvm_extract), f"--func={name}", native_ir.name, "-S", "-o",
         output.name], native_ir.parent, f"extract source closure {name}")
    text = output.read_text(encoding="utf-8")
    signature = selected_signature(text, name)
    functions, globals_, _calls, assembly = source_component.llvm_entities(text)
    selected = [item for item in functions if item["name"] == name]
    if len(selected) != 1 or any(not item["declaration"] for item in globals_):
        fail(f"selected source closure has mutable global state: {name}")
    if assembly:
        fail(f"selected source closure contains inline assembly: {name}")
    signature["ir_sha256"] = selected[0]["ir_sha256"]
    return text


def normalize_portable_ir(text: str, module: str) -> str:
    result = []
    for line in text.splitlines():
        if line.startswith("; ModuleID ="):
            result.append(f"; ModuleID = '{module}'")
        elif line.startswith("source_filename ="):
            result.append(f'source_filename = "{module}"')
        elif line.startswith("target datalayout ="):
            result.append(f'target datalayout = "{BPF_DATA_LAYOUT}"')
        elif line.startswith("target triple ="):
            result.append('target triple = "bpf"')
        elif line.startswith("attributes #"):
            line = re.sub(r'\s+"target-(?:cpu|features)"="[^"]*"', "", line)
            line = re.sub(r"(?:^|\s)(?:uwtable|sspstrong)(?=\s|$)", "", line)
            result.append(line)
        else:
            result.append(line)
    return "\n".join(result) + "\n"


def tail_import(ir: str, caller: Mapping[str, Any], provider: Mapping[str, Any]) -> dict[str, Any]:
    functions, globals_, calls, assembly = source_component.llvm_entities(ir)
    if globals_ or assembly or len(functions) != 1:
        fail("caller closure is not a stateless single-function component")
    external = [item for item in calls if item["callee"] != "llvm.dbg.value"]
    if len(external) != 1:
        fail("caller must contain one automatically discovered external import")
    lines = ir.splitlines()
    call_match = next((LLVM_SCALAR_CALL_RE.match(line) for line in lines
                       if LLVM_SCALAR_CALL_RE.match(line)), None)
    returns = [LLVM_RET_RE.match(line) for line in lines if LLVM_RET_RE.match(line)]
    if call_match is None or len(returns) != 1:
        fail("caller import is not the supported scalar tail-return form")
    ret = returns[0]
    if (call_match.group("callee") != provider["name"] or
            call_match.group("ret") != provider["return_type"] or
            ret.group("type") != caller["return_type"] or
            ret.group("value") != call_match.group("result") or
            caller["return_type"] != provider["return_type"]):
        fail("caller/provider return contract mismatch")
    arguments = source_component.split_arguments(call_match.group("args"))
    parsed = []
    for item in arguments:
        match = LLVM_VALUE_RE.search(item)
        if match is None:
            fail("caller import argument is not a direct scalar SSA value")
        parsed.append((match.group("type"), match.group("value")))
    expected = list(zip(provider["argument_types"], caller["argument_values"]))
    if (parsed != expected or caller["argument_types"] != provider["argument_types"]):
        fail("caller import is not an exact argument-preserving edge")
    meaningful = []
    in_body = False
    for line in lines:
        if source_component.LLVM_DEFINE_RE.match(line):
            in_body = True
            continue
        if in_body and line.strip() == "}":
            in_body = False
            continue
        if not in_body:
            continue
        stripped = line.strip()
        if (not stripped or stripped.endswith(":") or "@llvm.dbg." in stripped or
                LLVM_SCALAR_CALL_RE.match(line) or LLVM_RET_RE.match(line)):
            continue
        meaningful.append(stripped)
    if meaningful:
        fail("caller tail import contains additional executable operations")
    return {"caller": caller["name"], "provider": provider["name"],
            "signature": {"return": provider["return_type"],
                          "arguments": provider["argument_types"]},
            "caller_ir_sha256": functions[0]["ir_sha256"],
            "call_ir_sha256": external[0]["ir_sha256"],
            "lowering": "generated-synchronous-executor-root-tail-import-v1"}


def scalar_import(ir: str, caller: Mapping[str, Any],
                  provider: Mapping[str, Any]) -> dict[str, Any]:
    """Authenticate one argument-preserving scalar edge without erasing its CFG."""
    functions, globals_, calls, assembly = source_component.llvm_entities(ir)
    if globals_ or assembly or len(functions) != 1:
        fail("caller closure is not a stateless single-function component")
    external = [item for item in calls if item["callee"] != "llvm.dbg.value"]
    if len(external) != 1:
        fail("caller must contain one automatically discovered external import")
    matches = [match for line in ir.splitlines()
               if (match := LLVM_SCALAR_CALL_RE.match(line))]
    if len(matches) != 1:
        fail("caller import is not one direct scalar call")
    call = matches[0]
    if (call.group("callee") != provider["name"] or
            call.group("ret") != provider["return_type"] or
            caller["return_type"] != provider["return_type"]):
        fail("caller/provider return contract mismatch")
    parsed = []
    for item in source_component.split_arguments(call.group("args")):
        match = LLVM_VALUE_RE.search(item)
        if match is None:
            fail("caller import argument is not a direct scalar SSA value")
        parsed.append((match.group("type"), match.group("value")))
    expected = list(zip(provider["argument_types"], caller["argument_values"]))
    if parsed != expected or caller["argument_types"] != provider["argument_types"]:
        fail("caller import is not an exact argument-preserving edge")
    tail = False
    try:
        tail_import(ir, caller, provider)
        tail = True
    except GraphError:
        pass
    return {"caller": caller["name"], "provider": provider["name"],
            "signature": {"return": provider["return_type"],
                          "arguments": provider["argument_types"]},
            "caller_ir_sha256": functions[0]["ir_sha256"],
            "call_ir_sha256": external[0]["ir_sha256"],
            "tail": tail,
            "lowering": ("generated-synchronous-executor-root-tail-import-v1" if tail else
                         "linked-llvm-typed-portal-continuation-v1")}


def thread_portal_error_ir(ir: str, caller: Mapping[str, Any],
                           provider: Mapping[str, Any]) -> str:
    """Add an internal error channel while retaining the caller's LLVM body."""
    edge = scalar_import(ir, caller, provider)
    if edge["tail"]:
        fail("tail imports do not require continuation error threading")
    output = []
    changed_definition = changed_call = changed_declaration = 0
    for line in ir.splitlines(keepends=True):
        definition = source_component.LLVM_DEFINE_RE.match(line.rstrip("\n"))
        if definition and definition.group("name") == caller["name"]:
            close = line.rfind(")")
            if close < 0:
                fail("caller LLVM definition is malformed")
            separator = "" if not caller["argument_types"] else ", "
            line = line[:close] + separator + "ptr %ebpfos.portal.error" + line[close:]
            changed_definition += 1
        call = LLVM_SCALAR_CALL_RE.match(line.rstrip("\n"))
        if call and call.group("callee") == provider["name"]:
            close = line.rfind(")")
            line = line[:close] + ", ptr %ebpfos.portal.error" + line[close:]
            changed_call += 1
        declaration = LLVM_DECLARE_RE.match(line.rstrip("\n"))
        if declaration and declaration.group("name") == provider["name"]:
            close = line.rfind(")")
            separator = "" if not provider["argument_types"] else ", "
            line = line[:close] + separator + "ptr" + line[close:]
            changed_declaration += 1
        output.append(line)
    if (changed_definition, changed_call, changed_declaration) != (1, 1, 1):
        fail("caller continuation LLVM rewrite did not bind one exact edge")
    return "".join(output)


def collapse_tail_chain(
        wrappers: Sequence[tuple[str, Mapping[str, Any]]],
        provider: Mapping[str, Any]) -> dict[str, Any]:
    """Authenticate and collapse identity tail wrappers to one typed edge.

    Every removed frame is proven stateless, argument preserving, and an exact
    return of its sole callee by ``tail_import``.  Consequently the terminal
    provider observes the same arguments and owns all state effects, and its
    return is the source entry's return.  Nothing with a live post-call value
    is accepted by this lowering.
    """
    if not wrappers:
        fail("tail chain must contain a source entry")
    seen = {provider["name"]}
    target = provider
    reversed_edges = []
    for ir, wrapper in reversed(wrappers):
        if wrapper["name"] in seen:
            fail("tail chain is recursive")
        edge = tail_import(ir, wrapper, target)
        reversed_edges.append(edge)
        seen.add(wrapper["name"])
        target = wrapper
    edges = list(reversed(reversed_edges))
    return {
        "entry": wrappers[0][1]["name"],
        "terminal_provider": provider["name"],
        "edges": edges,
        "collapsed_frames": len(edges),
        "signature": edges[0]["signature"],
        "lowering": "source-proven-scalar-tail-chain-to-typed-call-v1",
        "live_value_continuations": 0,
    }


def interface(component: str, function: Mapping[str, Any]) -> dict[str, Any]:
    export = {**function,
              "dispatch_slot": source_component.dispatch_slot(component, function)}
    return source_component.call_interface(component, [export])


def provider_wrapper(function: Mapping[str, Any], method: int,
                     hold_iterations: int) -> str:
    args = ", ".join(source_component.SCALAR_TYPES[item]
                     for item in function["argument_types"])
    staged = [f"\t\tunsigned long long arg{index};"
              for index in range(len(function["argument_types"]))]
    staged += [f"\t\t__builtin_memcpy(&arg{index}, frame->input + {index * 8}, 8);"
               for index in range(len(function["argument_types"]))]
    typed = ", ".join(
        f"({source_component.SCALAR_TYPES[value]})arg{index}"
        for index, value in enumerate(function["argument_types"])
    )
    hold = []
    if hold_iterations:
        hold = [
            "\tvolatile unsigned long long hold = frame->method_id | frame->input_size | 1ULL;",
            "\tunsigned int hold_index;",
            "#pragma clang loop unroll(disable)",
            f"\tfor (hold_index = 0; hold_index < {hold_iterations}U; hold_index++) {{",
            "\t\tunsigned long long divisor = ((hold >> 1) & 255ULL) | 1ULL;",
            "\t\thold = (hold / divisor) ^ ((unsigned long long)hold_index * 1099511628211ULL);",
            "\t}",
        ]
    return "\n".join((
        "/* Generated from an exact LLVM scalar closure. */",
        "#define SEC(name) __attribute__((section(name), used))",
        "struct frame { unsigned int version, flags; unsigned long long method_id, object_id, epoch;",
        " unsigned int input_size, output_capacity; unsigned char input[128]; int status;",
        " unsigned int output_size; unsigned char output[128]; };",
        "_Static_assert(sizeof(struct frame) == 304, \"component frame drift\");",
        f"extern __attribute__((always_inline)) {source_component.SCALAR_TYPES[function['return_type']]} "
        f"{function['name']}({args});",
        f'SEC("{PROVIDER_SECTION}")',
        f"int {PROVIDER_SYMBOL}(struct frame *frame)", "{",
        "\tunsigned long long result;",
        f"\tif (frame->version != 1U || frame->flags || frame->method_id != {method}U)",
        "\t\treturn (int)(2U << 28 | 22U);",
        f"\tif (frame->input_size != {len(function['argument_types']) * 8}U || frame->output_capacity < 8U)",
        "\t\treturn (int)(2U << 28 | 22U);",
        *staged,
        *hold,
        f"\tresult = (unsigned long long){function['name']}({typed});",
        "\tframe->status = 0; frame->output_size = 8U;",
        "\t__builtin_memcpy(frame->output, &result, 8);",
        "\treturn 0;", "}",
        'char LICENSE[] SEC("license") = "GPL";', "",
    ))


def caller_source(caller: Mapping[str, Any], caller_method: int,
                  provider_method: int, role_type: int,
                  object_id: int | None) -> str:
    input_bytes = len(caller["argument_types"]) * 8
    object_expression = (f"0x{object_id:016x}ULL" if object_id is not None
                         else "frame->object_id")
    object_guard = "" if object_id is not None else " || !frame->object_id"
    return f"""/* Generated from a verified scalar tail-import edge. */
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
#define __type(name, value) typeof(value) *name
#define __ksym __attribute__((section(\".ksyms\")))
typedef unsigned char u8; typedef unsigned int u32; typedef unsigned long long u64;
struct frame {{ u32 version, flags; u64 method_id, object_id, epoch; u32 input_size, output_capacity;
 u8 input[128]; int status; u32 output_size; u8 output[128]; }};
struct import_entry {{ u64 object_id, role_type, provider_type_id, runtime_schema;
 u64 authority_ceiling, effect_ceiling, call_abi_id; u32 context_size, flags, method_id;
 u32 discriminator_offset, discriminator_size, reserved; u64 discriminator_value,
 discriminator_mask; u8 contract_digest[32], prototype_digest[32]; }};
struct import_manifest {{ u32 version, import_count, flags, reserved; u64 authority_ceiling,
 effect_ceiling; u8 provenance_digest[32]; struct import_entry imports[64]; }};
struct portal {{ u32 version, flags; u64 object_id, role_type, expected_epoch, observed_epoch;
 u32 provider_prog_id, provider_status, context_size, method_id; struct frame context; }};
_Static_assert(sizeof(struct frame) == 304, \"component frame drift\");
_Static_assert(sizeof(struct import_manifest) == 10304, \"import manifest drift\");
struct {{ __uint(type, 2); __uint(max_entries, 1); __type(key, u32);
 __type(value, struct import_manifest); }} {IMPORT_MAP} SEC(\".maps\");
static void *(*const map_lookup)(const void *, const void *) = (void *)1;
extern int {PORTAL_KFUNC}(void *call, u32 size) __ksym;
SEC(\"{CALLER_SECTION}\")
int {CALLER_SYMBOL}(struct frame *frame)
{{
 struct portal call = {{}}; const struct import_manifest *manifest; u32 key = 0; int error;
 manifest = map_lookup(&{IMPORT_MAP}, &key);
 if (!manifest || manifest->version != 1U) return -71;
 if (frame->version != 1U || frame->flags || frame->method_id != {caller_method}U{object_guard} ||
     frame->input_size != {input_bytes}U || frame->output_capacity < 8U) return -22;
 call.version = 1U; call.object_id = {object_expression};
 call.role_type = 0x{role_type:016x}ULL; call.context_size = sizeof(call.context);
 call.method_id = {provider_method}U; call.context.version = 1U;
 call.context.method_id = {provider_method}U; call.context.object_id = call.object_id;
 call.context.input_size = {input_bytes}U; call.context.output_capacity = 8U;
 __builtin_memcpy(call.context.input, frame->input, {input_bytes}U);
 error = {PORTAL_KFUNC}(&call, sizeof(call));
 if (error) return error;
 if (call.provider_status || call.context.status || call.context.output_size != 8U) return -71;
 frame->status = 0; frame->output_size = 8U;
 __builtin_memcpy(frame->output, call.context.output, 8U);
 /* Observation trailer is outside output_size and is not application state. */
 __builtin_memcpy(frame->output + 8, &call.observed_epoch, 8U);
 __builtin_memcpy(frame->output + 16, &call.provider_prog_id, 4U);
 return 0;
}}
char LICENSE[] SEC(\"license\") = \"GPL\";
"""


def continuation_caller_source(caller: Mapping[str, Any], provider: Mapping[str, Any],
                               caller_method: int, provider_method: int,
                               role_type: int, object_id: int | None) -> str:
    """Define the imported symbol as a portal and enter the original caller."""
    if object_id is None:
        fail("linked continuation requires a manifest-bound object identity")
    input_bytes = len(caller["argument_types"]) * 8
    object_expression = (f"0x{object_id:016x}ULL" if object_id is not None
                         else "frame->object_id")
    object_guard = "" if object_id is not None else " || !frame->object_id"
    types = [source_component.SCALAR_TYPES[item] for item in provider["argument_types"]]
    parameters = [f"{value} arg{index}" for index, value in enumerate(types)]
    parameters.append("int *portal_error")
    declaration_types = ", ".join(
        [source_component.SCALAR_TYPES[item] for item in caller["argument_types"]] + ["int *"])
    staged = []
    for index in range(len(types)):
        staged.extend((f" u64 arg{index}_bits = (u64)arg{index};",
                       f" __builtin_memcpy(call.context.input + {index * 8}, &arg{index}_bits, 8);"))
    loads = []
    for index, value in enumerate(types):
        loads.extend((f" u64 arg{index}_bits;",
                      f" __builtin_memcpy(&arg{index}_bits, frame->input + {index * 8}, 8);",
                      f" {value} arg{index} = ({value})arg{index}_bits;"))
    call_args = ", ".join([f"arg{index}" for index in range(len(types))] + ["&portal_error"])
    provider_type = source_component.SCALAR_TYPES[provider["return_type"]]
    caller_type = source_component.SCALAR_TYPES[caller["return_type"]]
    return f"""/* Generated typed portal linked to the original LLVM continuation. */
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
#define __type(name, value) typeof(value) *name
#define __ksym __attribute__((section(\".ksyms\")))
typedef unsigned char u8; typedef unsigned int u32; typedef unsigned long long u64;
struct frame {{ u32 version, flags; u64 method_id, object_id, epoch; u32 input_size, output_capacity;
 u8 input[128]; int status; u32 output_size; u8 output[128]; }};
struct import_entry {{ u64 object_id, role_type, provider_type_id, runtime_schema;
 u64 authority_ceiling, effect_ceiling, call_abi_id; u32 context_size, flags, method_id;
 u32 discriminator_offset, discriminator_size, reserved; u64 discriminator_value,
 discriminator_mask; u8 contract_digest[32], prototype_digest[32]; }};
struct import_manifest {{ u32 version, import_count, flags, reserved; u64 authority_ceiling,
 effect_ceiling; u8 provenance_digest[32]; struct import_entry imports[64]; }};
struct portal {{ u32 version, flags; u64 object_id, role_type, expected_epoch, observed_epoch;
 u32 provider_prog_id, provider_status, context_size, method_id; struct frame context; }};
_Static_assert(sizeof(struct frame) == 304, \"component frame drift\");
_Static_assert(sizeof(struct import_manifest) == 10304, \"import manifest drift\");
struct {{ __uint(type, 2); __uint(max_entries, 1); __type(key, u32);
 __type(value, struct import_manifest); }} {IMPORT_MAP} SEC(\".maps\");
static void *(*const map_lookup)(const void *, const void *) = (void *)1;
extern int {PORTAL_KFUNC}(void *call, u32 size) __ksym;
extern __attribute__((always_inline)) {caller_type} {caller['name']}({declaration_types});
__attribute__((always_inline)) {provider_type} {provider['name']}({', '.join(parameters)})
{{
 struct portal call = {{}}; const struct import_manifest *manifest; u32 key = 0; int error;
 manifest = map_lookup(&{IMPORT_MAP}, &key);
 if (!manifest || manifest->version != 1U) {{ *portal_error = -71; return 0; }}
 call.version = 1U; call.object_id = {object_expression};
 call.role_type = 0x{role_type:016x}ULL; call.context_size = sizeof(call.context);
 call.method_id = {provider_method}U; call.context.version = 1U;
 call.context.method_id = {provider_method}U; call.context.object_id = call.object_id;
 call.context.input_size = {input_bytes}U; call.context.output_capacity = 8U;
{chr(10).join(staged)}
 error = {PORTAL_KFUNC}(&call, sizeof(call));
 if (error) {{ *portal_error = error; return 0; }}
 if (call.provider_status || call.context.status || call.context.output_size != 8U) {{
  *portal_error = -71; return 0;
 }}
 u64 result_bits = 0;
 __builtin_memcpy(&result_bits, call.context.output, 8U);
 return ({provider_type})result_bits;
}}
SEC(\"{CALLER_SECTION}\")
int {CALLER_SYMBOL}(struct frame *frame)
{{
 int portal_error = 0; {caller_type} result;
 if (frame->version != 1U || frame->flags || frame->method_id != {caller_method}U{object_guard} ||
     frame->input_size != {input_bytes}U || frame->output_capacity < 8U) return -22;
{chr(10).join(loads)}
 result = {caller['name']}({call_args});
 if (portal_error) return portal_error;
 frame->status = 0; frame->output_size = 8U;
 u64 result_bits = (u64)result;
 __builtin_memcpy(frame->output, &result_bits, 8U);
 return 0;
}}
char LICENSE[] SEC(\"license\") = \"GPL\";
"""


def program_record(path: pathlib.Path, section_name: str,
                   allowed_relocations: set[str]) -> dict[str, Any]:
    parsed = elf_audit.parse_elf(path)
    section = parsed["section_by_name"].get(section_name)
    if not section or not section["size"] or section["size"] % 8:
        fail(f"generated BPF ELF lacks program section {section_name}")
    relocations = [item for item in parsed["relocations"]
                   if item["target_index"] == section["index"]]
    symbols = [item["symbol"] for item in relocations]
    if set(symbols) != allowed_relocations or len(symbols) != len(allowed_relocations):
        fail(f"generated program relocation closure differs: {sorted(symbols)}")
    image = parsed["data"][section["offset"]:section["offset"] + section["size"]]
    identity = "unrelocated_image_sha256" if relocations else "load_image_sha256"
    return {"elf_sha256": sha256_file(path), identity: sha256_bytes(image),
            "instructions": len(image) // 8, "section": section_name,
            "relocations": sorted(symbols)}


def graph_role(provider_component: str, provider_interface: Mapping[str, Any]) -> int:
    seed = hashlib.sha256(
        b"eBPFOS-source-component-role-v1\0" + provider_component.encode() + b"\0" +
        bytes.fromhex(provider_interface["interface_sha256"][7:])
    ).digest()
    return int.from_bytes(seed[:8], "little") or 1


def indexed_inventory_bindings(inventory: pathlib.Path,
                               functions: Sequence[Mapping[str, Any]],
                               vmlinux_sha256: str,
                               symbol_types: frozenset[int] = frozenset({2}),
                               include_state_details: bool = False) \
        -> dict[str, Any]:
    """Resolve a finite source root set without reparsing the 2.9 GiB stream.

    The manifest hash authenticates the entity stream.  Its authenticated
    symbols stream supplies the deterministic entity IDs, then mmap performs
    exact ID lookup and duplicate detection.  This remains O(inventory bytes)
    hashing once per build, not O(JSON entities x selected roots).
    """
    manifest_path = inventory.parent / "whole-image.manifest.json"
    manifest = source_component.strict_object(manifest_path)
    symbols_path = inventory.parent / "symbols.ndjson"
    record = manifest.get("artifacts", {}).get("symbols.ndjson") \
        if isinstance(manifest.get("artifacts"), dict) else None
    if (not symbols_path.is_file() or symbols_path.is_symlink() or
            not isinstance(record, dict) or record.get("file") != "symbols.ndjson" or
            record.get("bytes") != symbols_path.stat().st_size or
            record.get("sha256") != sha256_file(symbols_path)):
        fail("whole-image symbol index identity mismatch")
    targets = {item["name"] for item in functions}
    symbol_ids: dict[str, str] = {}
    with symbols_path.open("r", encoding="ascii") as source:
        for number, line in enumerate(source, 1):
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise GraphError(f"malformed symbol index at line {number}") from exc
            name = value.get("name") if isinstance(value, dict) else None
            if name not in targets:
                continue
            entity_id = value.get("entity_id")
            if (name in symbol_ids or not isinstance(entity_id, str) or
                    not SHA_RE.fullmatch(entity_id) or
                    value.get("type") not in symbol_types or
                    value.get("source_sha256") != vmlinux_sha256):
                fail(f"source graph symbol index is ambiguous or malformed: {name}")
            symbol_ids[name] = entity_id
    missing = sorted(targets - set(symbol_ids))
    if missing:
        fail("source graph symbols absent from exact whole-image index: " + ",".join(missing))
    found: dict[str, dict[str, Any]] = {}
    with inventory.open("rb") as source, mmap.mmap(
            source.fileno(), 0, access=mmap.ACCESS_READ) as data:
        for name, entity_id in symbol_ids.items():
            needle = f'"id":"{entity_id}"'.encode("ascii")
            offset = data.find(needle)
            if offset < 0 or data.find(needle, offset + len(needle)) >= 0:
                fail(f"source graph entity lookup is missing or duplicate: {name}")
            start = data.rfind(b"\n", 0, offset) + 1
            end = data.find(b"\n", offset)
            if end < 0:
                end = len(data)
            try:
                value = json.loads(data[start:end])
            except json.JSONDecodeError as exc:
                raise GraphError(f"malformed indexed entity for {name}") from exc
            classification = value.get("classification") if isinstance(value, dict) else None
            if (value.get("id") != entity_id or name not in value.get("aliases", []) or
                    value.get("source_sha256") != vmlinux_sha256 or
                    not isinstance(value.get("address"), int) or
                    not isinstance(value.get("size"), int) or value["size"] <= 0 or
                    not isinstance(classification, dict) or
                    classification.get("kind") != "source-recompile-required" or
                    classification.get("lowering") != "source-llvm-first" or
                    classification.get("classification_source") !=
                        "exact-x86-elf-inventory" or
                    classification.get("proof_status") !=
                        "source-component-binding-required" or
                    not SHA_RE.fullmatch(str(classification.get("binding_sha256"))) or
                    not SHA_RE.fullmatch(str(value.get("sha256")))):
                fail(f"indexed whole-image entity is not a source-first obligation: {name}")
            found[name] = {
                "entity_id": entity_id, "entity_sha256": value["sha256"],
                "source_image_sha256": value["source_sha256"],
                "native_classification": classification["kind"],
                "native_proof_status": classification["proof_status"],
                "address": value["address"], "size": value["size"],
            }
            if include_state_details:
                found[name]["aliases"] = sorted(value["aliases"])
                found[name]["section"] = value.get("section")
    return found


def unit_inputs(kernel: pathlib.Path, kernel_out: pathlib.Path,
                value: Mapping[str, Any]) -> tuple[pathlib.Path, pathlib.Path,
                                                   list[str], dict[str, Any]]:
    source = regular_under(kernel, value["translation_unit"]["source"], "source")
    command = regular_under(kernel_out, value["translation_unit"]["command"],
                            "Kbuild command")
    flags, context = source_component.parse_saved_command(command, source, kernel_out)
    return source, command, flags, context


def build(args: argparse.Namespace, output: pathlib.Path) -> dict[str, Any]:
    root = pathlib.Path(args.root).resolve()
    kernel = pathlib.Path(args.kernel).resolve()
    kernel_out = pathlib.Path(args.kernel_out).resolve()
    spec_path = pathlib.Path(args.spec).resolve()
    inventory = pathlib.Path(args.inventory).resolve()
    root_contract_path = pathlib.Path(args.root_contract).resolve()
    for path, what in ((spec_path, "spec"), (inventory, "inventory"),
                       (root_contract_path, "executor root contract")):
        if not path.is_file() or path.is_symlink():
            fail(f"{what} must be a regular non-symlink file")
    spec = source_component.strict_object(spec_path)
    validate_spec(spec)
    root_contract = source_component.strict_object(root_contract_path)
    hold_iterations = args.test_hold_iterations
    if (not isinstance(hold_iterations, int) or hold_iterations < 0 or
            hold_iterations > 65536):
        fail("source graph test hold iterations must be between 0 and 65536")
    if (root_contract_path.read_bytes() != canonical(root_contract) or
            root_contract.get("artifact_kind") != "ebpfos-executor-root-regression-contract" or
            root_contract.get("format_version") != 1):
        fail("executor root contract identity is invalid")
    try:
        object_id = int(root_contract["object_id"], 0)
    except (KeyError, TypeError, ValueError) as exc:
        raise GraphError("executor root object_id is invalid") from exc
    if not 0 < object_id < 1 << 64:
        fail("executor root object_id is out of range")
    clang = tool(args.clang)
    llvm_extract = tool(args.llvm_extract)
    llvm_link = tool(args.llvm_link)
    bpftool = tool(args.bpftool)
    provider_source, provider_command, provider_flags, provider_context = unit_inputs(
        kernel, kernel_out, spec["provider"]
    )
    caller_source_path, caller_command, caller_flags, caller_context = unit_inputs(
        kernel, kernel_out, spec["caller"]
    )
    stage = pathlib.Path(tempfile.mkdtemp(prefix=".source-graph-", dir=output.parent))
    try:
        units = []
        for kind, definition, source, flags in (
            ("provider", spec["provider"], provider_source, provider_flags),
            ("caller", spec["caller"], caller_source_path, caller_flags),
        ):
            native = stage / f"{kind}.native.ll"
            extracted = stage / f"{kind}.extracted.ll"
            run([str(clang), "-target", "x86_64-linux-gnu", "-O2", "-g", *flags,
                 "-ffile-prefix-map=" + str(root) + "=/ebpfos",
                 "-fdebug-compilation-dir=/ebpfos-source-stage", "-S", "-emit-llvm",
                 str(source), "-o", str(native)], kernel_out,
                f"{kind} exact source LLVM build")
            extracted_text = extract_function(native, definition["export"], extracted,
                                              llvm_extract)
            signature = selected_signature(extracted_text, definition["export"])
            signature["ir_sha256"] = next(
                item["ir_sha256"] for item in source_component.llvm_entities(extracted_text)[0]
                if item["name"] == definition["export"]
            )
            portable = stage / f"{kind}.portable.ll"
            portable.write_text(normalize_portable_ir(extracted_text, f"{kind}.portable.ll"),
                                encoding="utf-8")
            units.append((kind, definition, source, native, extracted, portable, signature))
        provider = units[0][6]
        caller = units[1][6]
        caller_extracted_text = units[1][4].read_text(encoding="utf-8")
        edge = scalar_import(caller_extracted_text, caller, provider)
        continuation = (collapse_tail_chain([(caller_extracted_text, caller)], provider)
                        if edge["tail"] else {
                            "entry": caller["name"], "terminal_provider": provider["name"],
                            "edges": [edge], "collapsed_frames": 0,
                            "signature": edge["signature"],
                            "lowering": "linked-llvm-typed-portal-continuation-v1",
                            "live_value_continuations": 1,
                        })
        provider_iface = interface(spec["provider"]["component_id"], provider)
        caller_iface = interface(spec["caller"]["component_id"], caller)
        provider_method = provider_iface["methods"][0]["method_id"]
        caller_method = caller_iface["methods"][0]["method_id"]
        role_type = graph_role(spec["provider"]["component_id"], provider_iface)
        vectors = []
        for vector in spec["runtime_vectors"]:
            if len(vector["args"]) != len(caller["argument_types"]):
                fail("runtime vector does not bind the caller signature")
            vectors.append({**vector, "caller_method_id": caller_method,
                            "provider_method_id": provider_method})

        wrapper = stage / "provider-wrapper.c"
        wrapper.write_text(
            provider_wrapper(provider, provider_method, hold_iterations),
            encoding="ascii",
        )
        wrapper_ir = stage / "provider-wrapper.ll"
        wrapper_abi_flags = [flag for flag in provider_flags
                             if flag in {"-fshort-wchar", "-funsigned-char"}]
        run([str(clang), "-target", "bpf", "-O2", "-g", *wrapper_abi_flags,
             "-fdebug-compilation-dir=/ebpfos-source-stage",
             "-S", "-emit-llvm",
             wrapper.name, "-o", wrapper_ir.name], stage, "provider wrapper LLVM build")
        linked = stage / "provider-linked.ll"
        run([str(llvm_link), "-S", units[0][5].name, wrapper_ir.name,
             "-o", linked.name],
            stage, "provider closure link")
        provider_ir = stage / "provider.ll"
        linked_text = normalize_portable_ir(linked.read_text(encoding="utf-8"),
                                            "provider.ll")
        provider_ir.write_text(source_component.inline_export_ir(linked_text, [provider]),
                               encoding="utf-8")
        provider_object = stage / "provider.bpf.o"
        run([str(clang), "-target", "bpf", "-O2", "-g", "-c", provider_ir.name,
             "-o", provider_object.name], stage, "canonical provider BPF build")

        caller_object = stage / "caller.bpf.o"
        caller_artifacts = ["caller.c"]
        generated_caller = stage / "caller.c"
        if edge["tail"]:
            generated_caller.write_text(
                caller_source(caller, caller_method, provider_method, role_type, object_id),
                encoding="ascii",
            )
            run([str(clang), "-target", "bpf", "-O2", "-g",
                 "-fdebug-compilation-dir=/ebpfos-source-stage", "-c",
                 generated_caller.name, "-o", caller_object.name], stage,
                "generated tail portal caller BPF build")
        else:
            threaded = stage / "caller-continuation.ll"
            threaded.write_text(normalize_portable_ir(
                thread_portal_error_ir(caller_extracted_text, caller, provider),
                threaded.name), encoding="utf-8")
            generated_caller.write_text(continuation_caller_source(
                caller, provider, caller_method, provider_method, role_type, object_id),
                encoding="ascii")
            wrapper_ir = stage / "caller-wrapper.ll"
            run([str(clang), "-target", "bpf", "-O2", "-g",
                 "-fdebug-compilation-dir=/ebpfos-source-stage", "-S", "-emit-llvm",
                 generated_caller.name, "-o", wrapper_ir.name], stage,
                "continuation portal wrapper LLVM build")
            linked_caller = stage / "caller-linked.ll"
            run([str(llvm_link), "-S", threaded.name, wrapper_ir.name,
                 "-o", linked_caller.name], stage, "continuation caller closure link")
            caller_ir = stage / "caller.ll"
            caller_ir.write_text(source_component.inline_export_ir(
                normalize_portable_ir(linked_caller.read_text(encoding="utf-8"), caller_ir.name),
                [caller, provider]), encoding="utf-8")
            run([str(clang), "-target", "bpf", "-O2", "-g", "-c", caller_ir.name,
                 "-o", caller_object.name], stage,
                "linked LLVM continuation BPF build")
            caller_artifacts.extend(["caller-continuation.ll", "caller-wrapper.ll",
                                     "caller-linked.ll", "caller.ll"])
        provider_program = program_record(provider_object, PROVIDER_SECTION, set())
        caller_program = program_record(caller_object, CALLER_SECTION,
                                        {IMPORT_MAP, PORTAL_KFUNC})
        btf_provider = run([str(bpftool), "btf", "dump", "file", str(provider_object),
                            "format", "raw"], root, "provider BTF dump")
        btf_caller = run([str(bpftool), "btf", "dump", "file", str(caller_object),
                          "format", "raw"], root, "caller BTF dump")
        if (not re.search(r"^\[\d+\] FUNC '" + PROVIDER_SYMBOL + r"'", btf_provider,
                          re.MULTILINE) or
                not re.search(r"^\[\d+\] FUNC '" + CALLER_SYMBOL + r"'", btf_caller,
                              re.MULTILINE)):
            fail("generated graph BTF lacks provider/caller entry")
        identity = source_component.inventory_identity(inventory, kernel_out / "vmlinux")
        native_bindings = indexed_inventory_bindings(
            inventory,
            [provider, caller],
            identity["vmlinux_sha256"],
        )
        provider_contract = {
            "artifact_kind": "ebpfos-generated-component-contract", "format_version": 1,
            "component_id": spec["provider"]["component_id"],
            "implementation": "canonical-bpf", "state_schema": [],
            "capabilities": ["compute.scalar"], "effects": ["compute.pure"],
            "authority": {"native_fallback": "forbidden"}, "imports": [],
            "exports": [{"name": provider["name"], "signature": {
                "return": provider["return_type"], "arguments": provider["argument_types"]},
                "method_id": provider_method}],
            "dispatch": {"kind": "generated-executor-root-provider",
                         "component_call": {**provider_iface, "section": PROVIDER_SECTION,
                                            "program": PROVIDER_SYMBOL}},
        }
        provider_contract_bytes = canonical(provider_contract)
        (stage / "provider.contract.json").write_bytes(provider_contract_bytes)
        import_binding = {
            "symbol": edge["provider"], "classification": "generated-import",
            "provider_component_id": spec["provider"]["component_id"],
            "role_type": role_type, "method_id": provider_method,
            "provider_type_id": provider_iface["provider_type_id"],
            "runtime_schema_u64": provider_iface["runtime_schema_u64"],
            "interface_sha256": provider_iface["interface_sha256"],
            "contract_sha256": sha256_bytes(provider_contract_bytes),
            "effects": ["compute.pure"], "capabilities": ["compute.scalar"],
        }
        caller_contract = {
            "artifact_kind": "ebpfos-generated-component-contract", "format_version": 1,
            "component_id": spec["caller"]["component_id"],
            "implementation": "canonical-bpf", "state_schema": [],
            "capabilities": ["compute.scalar"], "effects": ["compute.pure"],
            "authority": {"native_fallback": "forbidden"},
            "imports": [import_binding],
            "exports": [{"name": caller["name"], "signature": {
                "return": caller["return_type"], "arguments": caller["argument_types"]},
                "method_id": caller_method}],
            "dispatch": {"kind": "generated-synchronous-import-portal",
                         "component_call": {**caller_iface, "section": CALLER_SECTION,
                                            "program": CALLER_SYMBOL},
                         "edge": edge},
        }
        (stage / "caller.contract.json").write_bytes(canonical(caller_contract))
        classifications = [
            {"kind": "function", "component": "provider", "name": provider["name"],
             "classification": "canonical-bpf", "ir_sha256": provider["ir_sha256"]},
            {"kind": "function", "component": "caller", "name": caller["name"],
             "classification": "canonical-bpf", "ir_sha256": caller["ir_sha256"]},
            {"kind": "call", **edge, "classification": "generated-import",
             "binding_sha256": stable_id("source-graph-import-v1", canonical(import_binding))},
        ]
        (stage / "classifications.ndjson").write_bytes(
            b"".join(canonical(item) for item in classifications)
        )
        vector_rows = []
        for vector in vectors:
            args = ", ".join(f"0x{item:016x}ULL" for item in vector["args"])
            args = "{ " + args + " }"
            vector_rows.append(
                f"\t{{ .args = {args}, .expected = 0x{vector['expected']:016x}ULL }},"
            )
        header = "\n".join((
            "/* Deterministically generated by source_component_graph.py. */",
            "#ifndef EBPFOS_SOURCE_GRAPH_GENERATED_H", "#define EBPFOS_SOURCE_GRAPH_GENERATED_H",
            f'#define EBPFOS_SOURCE_GRAPH_ID "{spec["graph_id"]}"',
            f'#define EBPFOS_SOURCE_GRAPH_PROVIDER_OBJECT "provider.bpf.o"',
            f'#define EBPFOS_SOURCE_GRAPH_PROVIDER_SECTION "{PROVIDER_SECTION}"',
            f'#define EBPFOS_SOURCE_GRAPH_CALLER_OBJECT "caller.bpf.o"',
            f'#define EBPFOS_SOURCE_GRAPH_CALLER_SECTION "{CALLER_SECTION}"',
            f"#define EBPFOS_SOURCE_GRAPH_OBJECT_ID 0x{object_id:016x}ULL",
            f"#define EBPFOS_SOURCE_GRAPH_ROLE_TYPE 0x{role_type:016x}ULL",
            f"#define EBPFOS_SOURCE_GRAPH_PROVIDER_METHOD {provider_method}U",
            f"#define EBPFOS_SOURCE_GRAPH_CALLER_METHOD {caller_method}U",
            f"#define EBPFOS_SOURCE_GRAPH_INPUT_SIZE {len(caller['argument_types']) * 8}U",
            f"#define EBPFOS_SOURCE_GRAPH_VECTOR_COUNT {len(vectors)}U",
            f"#define EBPFOS_SOURCE_GRAPH_TEST_HOLD_ITERATIONS {hold_iterations}U",
            f'#define EBPFOS_SOURCE_GRAPH_PROVIDER_INTERFACE "{provider_iface["interface_sha256"]}"',
            f'#define EBPFOS_SOURCE_GRAPH_PROVIDER_ELF "{provider_program["elf_sha256"]}"',
            f'#define EBPFOS_SOURCE_GRAPH_CALLER_ELF "{caller_program["elf_sha256"]}"',
            "struct ebpfos_source_graph_vector { unsigned long long args[6], expected; };",
            "static const struct ebpfos_source_graph_vector ebpfos_source_graph_vectors[] = {",
            *vector_rows, "};", "#endif", "",
        ))
        (stage / "source-graph.generated.h").write_text(header, encoding="ascii")
        artifacts: dict[str, dict[str, Any]] = {}
        artifact_names = (
            "provider.native.ll", "provider.extracted.ll", "provider.portable.ll",
            "caller.native.ll", "caller.extracted.ll", "caller.portable.ll",
            "provider-wrapper.c", "provider-wrapper.ll", "provider-linked.ll",
            "provider.ll", "provider.bpf.o", *caller_artifacts, "caller.bpf.o",
            "provider.contract.json", "caller.contract.json", "classifications.ndjson",
            "source-graph.generated.h",
        )
        for name in artifact_names:
            path = stage / name
            artifacts[name] = {"bytes": path.stat().st_size, "sha256": sha256_file(path)}
        dependencies = {}
        for label, source, command, context in (
            ("provider", provider_source, provider_command, provider_context),
            ("caller", caller_source_path, caller_command, caller_context),
        ):
            dependencies[label] = {
                "source": str(source.relative_to(kernel)), "source_sha256": sha256_file(source),
                "command": str(command.relative_to(kernel_out)),
                "command_sha256": sha256_file(command), "kbuild_context": context,
                "native_ir_sha256": artifacts[f"{label}.native.ll"]["sha256"],
                "extracted_ir_sha256": artifacts[f"{label}.extracted.ll"]["sha256"],
                "selected_export": spec[label]["export"],
                "selection_scope": "exact-selected-function-closure;remaining-tu-required",
            }
        manifest = {
            "artifact_kind": "ebpfos-source-component-graph-package",
            "format_version": FORMAT_VERSION, "graph_id": spec["graph_id"],
            "inputs": {"spec_sha256": sha256_file(spec_path),
                       "config_sha256": sha256_file(kernel_out / ".config"),
                       "kernel_vmlinux_sha256": identity["vmlinux_sha256"],
                       "whole_image_entities_sha256": identity["entities_sha256"],
                       "whole_image_manifest_sha256": identity["manifest_sha256"],
                       "executor_root_contract_sha256": sha256_file(root_contract_path),
                       "source_graph_compiler_sha256": sha256_file(pathlib.Path(__file__).resolve()),
                       "units": dependencies},
            "artifacts": artifacts, "provider": {"component_id": spec["provider"]["component_id"],
                "function": provider, "interface": provider_iface,
                "role_type": role_type, "program": provider_program},
            "caller": {"component_id": spec["caller"]["component_id"],
                "function": caller, "interface": caller_iface, "program": caller_program},
            "import": import_binding, "edge": edge,
            "continuation_lowering": continuation, "runtime_vectors": vectors,
            "whole_image_reconciliation": native_bindings,
            "counts": {"translation_units": 2, "selected_functions": 2,
                       "canonical_bpf": 2, "generated_imports": 1,
                       "koperation": 0, "unknown": 0,
                       "remaining_tu_entities_closed": False},
            "boundary": {"source_llvm_first": True, "native_fallback": 0,
                         "x86_instruction_lifter": "audit-only-not-used",
                         "xdp": "not-used", "publication": "not-yet-executed",
                         "hot_replacement_claim": False, "roles_closed": 0,
                         "test_oracle": {"kind": "canonical-bpf-bounded-pacing",
                                         "iterations": hold_iterations},
                         "whole_tu_claim": False, "whole_kernel_claim": False},
        }
        (stage / "source-graph.manifest.json").write_bytes(canonical(manifest))
        if output.exists():
            fail(f"output already exists: {output}")
        stage.rename(output)
        return manifest
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def verify(args: argparse.Namespace) -> dict[str, Any]:
    output = pathlib.Path(args.output).resolve()
    manifest_path = output / "source-graph.manifest.json"
    manifest = source_component.strict_object(manifest_path)
    if manifest_path.read_bytes() != canonical(manifest):
        fail("source graph manifest is not canonical")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, dict) or not artifacts:
        fail("source graph artifact index is absent")
    expected_files = {"source-graph.manifest.json", *artifacts}
    entries = list(output.iterdir())
    if ({item.name for item in entries} != expected_files or
            any(not item.is_file() or item.is_symlink() for item in entries)):
        fail("source graph recorded file closure differs")
    for name, record in artifacts.items():
        if (not isinstance(name, str) or not name or "/" in name or
                not isinstance(record, dict) or set(record) != {"bytes", "sha256"}):
            fail("source graph artifact index is malformed")
        path = output / name
        if (record["bytes"] != path.stat().st_size or
                record["sha256"] != sha256_file(path)):
            fail(f"source graph recorded artifact mismatch: {name}")
    temporary = pathlib.Path(tempfile.mkdtemp(prefix="source-graph-verify-"))
    rebuilt = temporary / "package"
    try:
        expected = build(args, rebuilt)
        actual_names = {item.name for item in output.iterdir()}
        expected_names = {item.name for item in rebuilt.iterdir()}
        if actual_names != expected_names:
            fail("source graph package file closure differs")
        for name in expected_names:
            if (output / name).read_bytes() != (rebuilt / name).read_bytes():
                fail(f"source graph artifact mismatch: {name}")
        if expected != manifest:
            fail("source graph manifest differs from exact rebuild")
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
    parser.add_argument("--root-contract", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--clang", default="clang")
    parser.add_argument("--llvm-extract", default="llvm-extract")
    parser.add_argument("--llvm-link", default="llvm-link")
    parser.add_argument("--bpftool", default="bpftool")
    parser.add_argument("--test-hold-iterations", type=int, default=0)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        result = build(args, pathlib.Path(args.output).resolve()) \
            if args.command == "generate" else verify(args)
    except (GraphError, elf_audit.ElfAuditError) as exc:
        print(f"source-component-graph: {exc}", file=sys.stderr)
        return 2
    print("SOURCE_COMPONENT_GRAPH_%s_PASS graph=%s tus=%d canonical_bpf=%d "
          "generated_imports=%d koperation=%d unknown=%d provider_programs=1 "
          "caller_programs=1 native_fallback=0 whole_tu_claim=NOT_MADE "
          "hot_replacement_claim=NOT_MADE" %
          (args.command.upper(), result["graph_id"], result["counts"]["translation_units"],
           result["counts"]["canonical_bpf"], result["counts"]["generated_imports"],
           result["counts"]["koperation"], result["counts"]["unknown"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
