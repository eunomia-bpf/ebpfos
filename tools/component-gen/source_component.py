#!/usr/bin/env python3
"""Compile a kernel translation unit into a typed canonical-eBPF component.

The input is a real Kbuild translation unit and its saved ``.cmd`` context.
The component description selects the input; the compiler contains no
translation-unit or function-name branches.  This first ABI admits scalar
ordinary-C functions and fails closed on unbound imports, inline assembly, and
architecture effects.  Those failures carry machine-readable KOperation
obligations rather than falling back to native execution.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Mapping, Sequence

import elf_audit


FORMAT_VERSION = 1
PROGRAM_SECTION = "xdp/ebpfos_source_component"
PROGRAM_SYMBOL = "ebpfos_source_dispatch"
CALL_PROGRAM_SECTION = "syscall/ebpfos_source_component_call"
CALL_PROGRAM_SYMBOL = "ebpfos_source_component_call"
SCALAR_TYPES = {"i8": "unsigned char", "i16": "unsigned short",
                "i32": "unsigned int", "i64": "unsigned long long"}
LLVM_DEFINE_RE = re.compile(
    r"^define\s+(?P<head>.+?)\s+@(?P<name>[A-Za-z_.$][\w.$]*)"
    r"\((?P<args>.*)\)(?P<tail>.*)\{$"
)
LLVM_GLOBAL_RE = re.compile(r"^@(?P<name>[A-Za-z_.$][\w.$]*)\s*=\s*(?P<body>.+)$")
LLVM_CALL_RE = re.compile(r"\b(?:call|invoke)\b.*?@(?P<name>[A-Za-z_.$][\w.$]*)\s*\(")
LLVM_TYPE_RE = re.compile(r"(?<![\w.])(i(?:8|16|32|64))(?![\w.])")
LLVM_DEFINE_ATTRIBUTE_RE = re.compile(
    r"^define\s+.*?@(?P<name>[A-Za-z_.$][\w.$]*)\(.*\).*?#(?P<group>\d+)(?:\s|$)"
)
SHA_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
CODEGEN_PROFILES = {
    "portable-v1": {
        "id": "portable-v1",
        "target": "bpf",
        "clang_flags": [],
        "semantics": "canonical-bpf-v1",
    },
    "alu32-v3": {
        "id": "alu32-v3",
        "target": "bpf",
        "clang_flags": ["-mcpu=v3"],
        "semantics": "canonical-bpf-v1",
    },
}


class SourceComponentError(ValueError):
    """A deterministic source-component classification/build failure."""


def fail(message: str) -> None:
    raise SourceComponentError(message)


def strict_object(path: pathlib.Path) -> dict[str, Any]:
    def no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        value: dict[str, Any] = {}
        for key, item in pairs:
            if key in value:
                fail(f"duplicate JSON key {key!r} in {path}")
            value[key] = item
        return value

    try:
        value = json.loads(path.read_text(encoding="utf-8"),
                           object_pairs_hook=no_duplicates)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SourceComponentError(f"cannot read {path}: {exc}") from exc
    if not isinstance(value, dict):
        fail(f"JSON root must be an object: {path}")
    return value


def canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode(
        "ascii"
    )


def sha256_bytes(value: bytes) -> str:
    return "sha256:" + hashlib.sha256(value).hexdigest()


sha256_file = elf_audit.sha256_file


def stable_id(*parts: object) -> str:
    return sha256_bytes("\0".join(str(part) for part in parts).encode("utf-8"))


def run(command: Sequence[str], cwd: pathlib.Path, what: str) -> str:
    try:
        result = subprocess.run(
            list(command), cwd=cwd, env=elf_audit.controlled_environment(),
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = (exc.stderr or exc.stdout or "command failed").strip() \
            if isinstance(exc, subprocess.CalledProcessError) else str(exc)
        fail(f"{what} failed: {detail}")
    return result.stdout


def tool(path: str) -> pathlib.Path:
    candidate = pathlib.Path(path)
    if not candidate.is_absolute():
        found = shutil.which(path)
        if found is None:
            fail(f"required tool is unavailable: {path}")
        candidate = pathlib.Path(found)
    candidate = candidate.resolve()
    if not candidate.is_file() or not os.access(candidate, os.X_OK):
        fail(f"required tool is not executable: {candidate}")
    return candidate


def validate_spec(value: Mapping[str, Any]) -> None:
    if set(value) != {"format_version", "artifact_kind", "component_id",
                       "translation_unit", "runtime_vectors", "imports",
                       "koperation_bindings"}:
        fail("source component spec has unknown or missing fields")
    if (value["format_version"] != FORMAT_VERSION or
            value["artifact_kind"] != "ebpfos-source-component-input"):
        fail("wrong source component input format")
    if not isinstance(value["component_id"], str) or not value["component_id"]:
        fail("component_id must be nonempty")
    unit = value["translation_unit"]
    if not isinstance(unit, dict) or set(unit) != {"source", "command"}:
        fail("translation_unit must contain source and command")
    for key in ("source", "command"):
        if not isinstance(unit[key], str) or not unit[key] or pathlib.Path(unit[key]).is_absolute():
            fail(f"translation_unit.{key} must be a nonempty relative path")
        if ".." in pathlib.Path(unit[key]).parts:
            fail(f"translation_unit.{key} must not escape its declared root")
    for key in ("runtime_vectors", "imports", "koperation_bindings"):
        if not isinstance(value[key], list):
            fail(f"{key} must be a list")
    for vector in value["runtime_vectors"]:
        if (not isinstance(vector, dict) or set(vector) != {"export", "args", "expected"}
                or not isinstance(vector["export"], str)
                or not isinstance(vector["args"], list)
                or not all(isinstance(item, int) and 0 <= item < 1 << 64
                           for item in vector["args"])
                or not isinstance(vector["expected"], int)
                or not 0 <= vector["expected"] < 1 << 64):
            fail("runtime vector has invalid shape")
    for item in value["imports"]:
        if (not isinstance(item, dict) or
                set(item) != {"symbol", "contract", "effects", "capabilities"} or
                not isinstance(item["symbol"], str) or not item["symbol"] or
                not isinstance(item["contract"], str) or not item["contract"] or
                not all(isinstance(item[field], list) and item[field]
                        and all(isinstance(entry, str) and entry for entry in item[field])
                        for field in ("effects", "capabilities"))):
            fail("import declaration has invalid shape")
    for item in value["koperation_bindings"]:
        if (not isinstance(item, dict) or
                set(item) != {"obligation_sha256", "descriptor", "effects", "capabilities"}
                or not isinstance(item["obligation_sha256"], str)
                or not SHA_RE.fullmatch(item["obligation_sha256"])
                or not isinstance(item["descriptor"], str) or not item["descriptor"]
                or not all(isinstance(item[field], list) and item[field]
                           and all(isinstance(entry, str) and entry
                                   for entry in item[field])
                           for field in ("effects", "capabilities"))):
            fail("KOperation binding has invalid shape")


def effect_registry(path: pathlib.Path) -> tuple[dict[str, Any], list[tuple[re.Pattern[str], dict[str, Any]]]]:
    value = strict_object(path)
    if (set(value) != {"artifact_kind", "format_version", "koperation_import_patterns"}
            or value["format_version"] != 1
            or value["artifact_kind"] != "ebpfos-source-effect-registry"
            or not isinstance(value["koperation_import_patterns"], list)
            or not value["koperation_import_patterns"]):
        fail("source effect registry has invalid envelope")
    patterns = []
    for item in value["koperation_import_patterns"]:
        if (not isinstance(item, dict)
                or set(item) != {"pattern", "effect", "capability"}
                or not all(isinstance(item[key], str) and item[key] for key in item)):
            fail("source effect registry entry is malformed")
        try:
            compiled = re.compile(item["pattern"])
        except re.error as exc:
            raise SourceComponentError("invalid source effect registry pattern") from exc
        patterns.append((compiled, item))
    return value, patterns


def donor_manifest(path: pathlib.Path) -> dict[str, Any]:
    value = strict_object(path)
    if (set(value) != {"adaptations", "commit", "excluded", "license", "source"}
            or value["source"] != "https://github.com/eunomia-bpf/bpf-benchmark"
            or value["license"] != "GPL-2.0"
            or not isinstance(value["commit"], str)
            or not re.fullmatch(r"[0-9a-f]{40}", value["commit"])
            or not isinstance(value["adaptations"], list) or not value["adaptations"]
            or not isinstance(value["excluded"], list) or not value["excluded"]
            or not any(isinstance(item, dict)
                       and item.get("path", "").endswith("native_lab.c")
                       and "verifier bypass" in item.get("reason", "")
                       for item in value["excluded"])):
        fail("KOperation donor manifest violates the source compiler policy")
    return value


def parse_saved_command(path: pathlib.Path, source: pathlib.Path,
                        kernel_out: pathlib.Path) -> tuple[list[str], dict[str, Any]]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise SourceComponentError(f"cannot read Kbuild command {path}: {exc}") from exc
    saved = [line.split(":=", 1)[1].strip() for line in text.splitlines()
             if line.startswith("savedcmd_") and ":=" in line]
    sources = [line.split(":=", 1)[1].strip() for line in text.splitlines()
               if line.startswith("source_") and ":=" in line]
    if len(saved) != 1 or len(sources) != 1:
        fail("Kbuild .cmd must contain exactly one saved command and source")
    try:
        arguments = shlex.split(saved[0], posix=True)
    except ValueError as exc:
        raise SourceComponentError("malformed saved Kbuild command") from exc
    postprocess: list[dict[str, str]] = []
    separators = [index for index, value in enumerate(arguments) if value == ";"]
    if separators:
        if len(separators) != 1:
            fail("saved Kbuild command has multiple postprocess stages")
        split = separators[0]
        trailing = arguments[split + 1:]
        if (len(trailing) < 2
                or pathlib.Path(trailing[0]).name != "objtool"):
            fail("unclassified Kbuild command postprocess stage")
        postprocess.append({
            "tool": "objtool",
            "command_sha256": sha256_bytes(
                "\0".join(trailing).encode("utf-8")),
        })
        arguments = arguments[:split]
    recorded_source = pathlib.Path(sources[0])
    if not recorded_source.is_absolute():
        recorded_source = kernel_out / recorded_source
    if recorded_source.resolve() != source.resolve():
        fail("Kbuild .cmd source does not match component source")
    compile_source = pathlib.Path(arguments[-1]) if len(arguments) >= 2 else None
    if compile_source is not None and not compile_source.is_absolute():
        compile_source = kernel_out / compile_source
    if compile_source is None or compile_source.resolve() != source.resolve():
        fail("saved Kbuild compile input does not match component source")

    compile_flags: list[str] = []
    translated: list[dict[str, str]] = []
    ignored: list[dict[str, str]] = []
    semantic_flags = {
        "-nostdinc", "-fshort-wchar", "-funsigned-char", "-fms-extensions",
        "-fno-strict-aliasing", "-fno-strict-overflow",
        "-fno-delete-null-pointer-checks", "-fno-builtin-wcslen",
        "-ffreestanding",
    }
    known_codegen_prefixes = (
        "-fno-PIE", "-fno-common", "-fcf-protection=", "-fno-jump-tables",
        "-fPIC", "-fno-function-sections", "-fno-data-sections",
        "-fno-omit-frame-pointer", "-fintegrated-as",
        "-falign-", "-fno-asynchronous-unwind-tables", "-fpatchable-function-entry=",
        "-fstack-protector", "-fno-stack-protector", "-ftrivial-auto-var-init=",
        "-fno-stack-clash-protection",
        "-fconserve-stack", "-fstrict-flex-arrays=", "-fno-stack-check",
        "-fno-allow-store-data-races", "-fomit-frame-pointer",
        "-mindirect-", "-mfunction-return=", "-mno-", "-mpreferred-",
        "-mskip-", "-march=", "-mtune=", "-mcmodel=", "-mstack-",
        "-mrecord-mcount", "-mfentry", "-pg",
        "--target=",
        "-W", "-g", "-Wp,-MMD,",
    )
    output_argument: pathlib.Path | None = None
    index = 1
    while index < len(arguments) - 1:
        current = arguments[index]
        if current in {"-I", "-isystem", "-include", "-D", "-U"}:
            if index + 1 >= len(arguments) - 1:
                fail(f"truncated Kbuild option {current}")
            compile_flags.extend((current, arguments[index + 1]))
            index += 2
            continue
        if current.startswith(("-I", "-D", "-U")) and len(current) > 2:
            compile_flags.append(current)
        elif current.startswith("-std=") or current in semantic_flags:
            compile_flags.append(current)
        elif current == "-m64":
            compile_flags.append("-D__x86_64__")
            translated.append({"from": current, "to": "-D__x86_64__"})
        elif current.startswith("-fmacro-prefix-map="):
            compile_flags.append(current)
        elif current == "-c" or re.fullmatch(r"-O(?:[0-3]|s|g|z)", current):
            ignored.append({"flag": current, "reason": "compiler-owned-output-mode"})
        elif current == "-o":
            if index + 1 >= len(arguments) - 1:
                fail("truncated Kbuild -o")
            output_argument = pathlib.Path(arguments[index + 1])
            ignored.append({"flag": current + " " + arguments[index + 1],
                            "reason": "compiler-owned-output-path"})
            index += 2
            continue
        elif current.startswith(known_codegen_prefixes):
            ignored.append({"flag": current, "reason": "native-codegen-or-diagnostic"})
        else:
            fail(f"unclassified Kbuild compiler flag: {current}")
        index += 1
    if postprocess:
        postprocess_output = pathlib.Path(trailing[-1])
        if output_argument is None:
            fail("objtool postprocess lacks compiler output binding")
        if not output_argument.is_absolute():
            output_argument = kernel_out / output_argument
        if not postprocess_output.is_absolute():
            postprocess_output = kernel_out / postprocess_output
        if postprocess_output.resolve() != output_argument.resolve():
            fail("objtool postprocess object does not match compiler output")
    compile_flags.extend(("-D__DISABLE_EXPORTS", "-D__TARGET_ARCH_x86"))
    return compile_flags, {
        "saved_command_sha256": sha256_bytes(saved[0].encode("utf-8")),
        "compiler": arguments[0],
        "translated": translated,
        "ignored": ignored,
        "postprocess": postprocess,
        "compile_flags": compile_flags,
    }


def split_arguments(text: str) -> list[str]:
    if not text.strip():
        return []
    result: list[str] = []
    depth = 0
    start = 0
    for index, character in enumerate(text):
        if character in "([{<":
            depth += 1
        elif character in ")]}>":
            depth -= 1
        elif character == "," and depth == 0:
            result.append(text[start:index].strip())
            start = index + 1
    result.append(text[start:].strip())
    if depth:
        fail("unbalanced LLVM function argument list")
    return result


def scalar_type(text: str, what: str) -> str:
    types = LLVM_TYPE_RE.findall(text)
    if len(types) != 1 or types[0] not in SCALAR_TYPES:
        fail(f"{what} uses unsupported non-scalar LLVM type: {text}")
    return types[0]


def llvm_entities(ir: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]],
                                    list[dict[str, Any]], list[dict[str, Any]]]:
    lines = ir.splitlines()
    functions: list[dict[str, Any]] = []
    globals_: list[dict[str, Any]] = []
    calls: list[dict[str, Any]] = []
    assembly: list[dict[str, Any]] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        match = LLVM_DEFINE_RE.match(line)
        if match:
            block = [line]
            depth = line.count("{") - line.count("}")
            index += 1
            while index < len(lines) and depth:
                block.append(lines[index])
                depth += lines[index].count("{") - lines[index].count("}")
                index += 1
            if depth:
                fail(f"unterminated LLVM function {match.group('name')}")
            head_types = LLVM_TYPE_RE.findall(match.group("head"))
            if not head_types:
                fail(f"cannot resolve return type for {match.group('name')}")
            return_type = head_types[-1]
            args = [scalar_type(arg, f"argument of {match.group('name')}")
                    for arg in split_arguments(match.group("args"))]
            body = "\n".join(block) + "\n"
            function = {
                "name": match.group("name"), "return_type": return_type,
                "argument_types": args, "ir_sha256": sha256_bytes(body.encode("utf-8")),
                "external": " internal " not in f" {match.group('head')} ",
            }
            functions.append(function)
            for number, body_line in enumerate(block, 1):
                if " asm " in body_line or " asm(" in body_line:
                    assembly.append({
                        "function": function["name"], "line": number,
                        "ir": body_line.strip(),
                        "obligation_sha256": stable_id("llvm-inline-asm-v1", body_line.strip()),
                    })
                call = LLVM_CALL_RE.search(body_line)
                if call and not call.group("name").startswith("llvm."):
                    calls.append({"caller": function["name"], "callee": call.group("name"),
                                  "ir_sha256": sha256_bytes(body_line.strip().encode("utf-8"))})
            continue
        global_match = LLVM_GLOBAL_RE.match(line)
        if global_match and not global_match.group("name").startswith("llvm."):
            globals_.append({"name": global_match.group("name"),
                             "ir_sha256": sha256_bytes((line + "\n").encode("utf-8")),
                             "declaration": " external " in f" {global_match.group('body')} "})
        index += 1
    if not functions:
        fail("translation unit has no live LLVM function definitions")
    names = [item["name"] for item in functions]
    if len(names) != len(set(names)):
        fail("duplicate LLVM function definition")
    return functions, globals_, calls, assembly


def dispatch_slot(component: str, function: Mapping[str, Any]) -> int:
    signature = f"{function['return_type']}({','.join(function['argument_types'])})"
    digest = hashlib.sha256(
        f"ebpfos-source-method-u32-v1\0{component}\0{function['name']}\0{signature}".encode()
    ).digest()
    # The generated executor import key and portal request both carry a u32
    # method identity.  Derive that width here so no downstream stage can
    # silently truncate an otherwise valid source contract.
    value = int.from_bytes(digest[:4], "little")
    return value or 1


def call_interface(component: str, exports: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    methods = [
        {
            "method_id": item["dispatch_slot"],
            "signature": {
                "return": item["return_type"],
                "arguments": item["argument_types"],
            },
            "input_bytes": len(item["argument_types"]) * 8,
            "output_bytes": 8,
        }
        for item in exports
    ]
    methods.sort(key=lambda item: item["method_id"])
    schema = {
        "abi": "ebpfos-component-call-frame-v1",
        "context_size": 304,
        "argument_encoding": "little-endian-u64-slots",
        "result_encoding": "little-endian-u64",
        "methods": methods,
    }
    interface_sha256 = sha256_bytes(canonical(schema))
    component_digest = hashlib.sha256(
        b"ebpfos-source-component-id-v1\0" + component.encode("utf-8") +
        b"\0" + interface_sha256.encode("ascii")
    ).digest()
    return {
        **schema,
        "interface_sha256": interface_sha256,
        "provider_type_id": int.from_bytes(component_digest[:8], "little") or 1,
        "runtime_schema_u64": int.from_bytes(component_digest[8:16], "little") or 1,
    }


def inline_export_ir(ir: str, exports: Sequence[Mapping[str, Any]]) -> str:
    """Make source exports inlineable into generated verifier entry programs.

    This is a signature-driven LLVM lowering rule, not a function allowlist.
    The final ELF audit fails closed if LLVM leaves any local call or other
    relocation in the component-call entry section.
    """
    targets = {item["name"] for item in exports}
    groups: dict[str, str] = {}
    for line in ir.splitlines():
        match = LLVM_DEFINE_ATTRIBUTE_RE.match(line)
        if match and match.group("name") in targets:
            if match.group("name") in groups:
                fail(f"duplicate linked LLVM export {match.group('name')}")
            groups[match.group("name")] = match.group("group")
    missing = sorted(targets - set(groups))
    if missing:
        fail("linked LLVM module lacks export definition(s): " + ",".join(missing))
    target_groups = set(groups.values())
    seen: set[str] = set()
    output = []
    for line in ir.splitlines(keepends=True):
        match = re.match(r"^attributes #(\d+) = \{(?P<body>.*)\}\s*$", line.rstrip("\n"))
        if not match or match.group(1) not in target_groups:
            output.append(line)
            continue
        body = match.group("body")
        if re.search(r"(?:^|\s)(?:optnone|noinline)(?:\s|$)", body):
            fail("source export carries an incompatible LLVM noinline/optnone attribute")
        if not re.search(r"(?:^|\s)alwaysinline(?:\s|$)", body):
            body = " alwaysinline" + body
        output.append(f"attributes #{match.group(1)} = {{{body}}}\n")
        seen.add(match.group(1))
    if seen != target_groups:
        fail("linked LLVM export attribute group is absent")
    return "".join(output)


def wrapper_source(component: str, exports: Sequence[Mapping[str, Any]]) -> str:
    declarations = []
    xdp_cases = []
    call_cases = []
    for function in exports:
        args = ", ".join(SCALAR_TYPES[item] for item in function["argument_types"])
        declarations.append(
            f"extern __attribute__((always_inline)) "
            f"{SCALAR_TYPES[function['return_type']]} {function['name']}({args});"
        )
        call_args = ", ".join(
            f"({SCALAR_TYPES[value]})request->args[{index}]"
            for index, value in enumerate(function["argument_types"])
        )
        xdp_cases.extend((
            f"\tcase {function['dispatch_slot']}ULL:",
            f"\t\trequest->result = (unsigned long long){function['name']}({call_args});",
            "\t\trequest->status = 0;",
            "\t\treturn 2;",
        ))
        staged = [
            f"\t\tunsigned long long arg{index};"
            for index in range(len(function["argument_types"]))
        ]
        staged.extend(
            f"\t\t__builtin_memcpy(&arg{index}, frame->input + {index * 8}, 8);"
            for index in range(len(function["argument_types"]))
        )
        typed_args = ", ".join(
            f"({SCALAR_TYPES[value]})arg{index}"
            for index, value in enumerate(function["argument_types"])
        )
        call_cases.extend((
            f"\tcase {function['dispatch_slot']}ULL: {{",
            *staged,
            f"\t\tif (frame->input_size != {len(function['argument_types']) * 8}U ||",
            "\t\t    frame->output_capacity < 8U)",
            "\t\t\treturn EBPFOS_SOURCE_CALL_FAULT;",
            f"\t\tresult = (unsigned long long){function['name']}({typed_args});",
            "\t\tframe->status = 0;",
            "\t\tframe->output_size = 8U;",
            "\t\t__builtin_memcpy(frame->output, &result, 8);",
            "\t\treturn 0;",
            "\t}",
        ))
    return "\n".join((
        "/* Deterministically generated; source functions are not transcribed here. */",
        "#define SEC(name) __attribute__((section(name), used))",
        "#define EBPFOS_SOURCE_CALL_ABI_VERSION 1U",
        "#define EBPFOS_SOURCE_CALL_INPUT_SIZE 128U",
        "#define EBPFOS_SOURCE_CALL_OUTPUT_SIZE 128U",
        "#define EBPFOS_SOURCE_CALL_FAULT ((int)(2U << 28 | 22U))",
        "struct xdp_md { unsigned int data; unsigned int data_end; unsigned int data_meta;",
        "                unsigned int ingress_ifindex; unsigned int rx_queue_index; unsigned int egress_ifindex; };",
        "struct ebpfos_source_request { unsigned long long dispatch_slot;",
        "        unsigned long long args[6]; unsigned long long result; unsigned long long status; };",
        "struct ebpfos_source_call_frame { unsigned int version; unsigned int flags;",
        "        unsigned long long method_id; unsigned long long object_id;",
        "        unsigned long long epoch; unsigned int input_size; unsigned int output_capacity;",
        "        unsigned char input[EBPFOS_SOURCE_CALL_INPUT_SIZE]; int status;",
        "        unsigned int output_size; unsigned char output[EBPFOS_SOURCE_CALL_OUTPUT_SIZE]; };",
        "_Static_assert(sizeof(struct ebpfos_source_call_frame) == 304, \"component call ABI drift\");",
        *declarations,
        f'SEC("{PROGRAM_SECTION}")',
        f"int {PROGRAM_SYMBOL}(struct xdp_md *context)",
        "{",
        "\tvoid *data = (void *)(long)context->data;",
        "\tvoid *data_end = (void *)(long)context->data_end;",
        "\tstruct ebpfos_source_request *request = data;",
        "\tif ((void *)(request + 1) > data_end)",
        "\t\treturn 0;",
        "\tswitch (request->dispatch_slot) {",
        *xdp_cases,
        "\tdefault:", "\t\treturn 0;", "\t}", "}",
        f'SEC("{CALL_PROGRAM_SECTION}")',
        f"int {CALL_PROGRAM_SYMBOL}(struct ebpfos_source_call_frame *frame)",
        "{",
        "\tunsigned long long result;",
        "\tif (frame->version != EBPFOS_SOURCE_CALL_ABI_VERSION || frame->flags)",
        "\t\treturn EBPFOS_SOURCE_CALL_FAULT;",
        "\tswitch (frame->method_id) {",
        *call_cases,
        "\tdefault:", "\t\treturn EBPFOS_SOURCE_CALL_FAULT;", "\t}", "}",
        'char LICENSE[] SEC("license") = "GPL";', "",
    ))


def inventory_identity(path: pathlib.Path, vmlinux: pathlib.Path) -> dict[str, str]:
    manifest_path = path.parent / "whole-image.manifest.json"
    if (not manifest_path.is_file() or manifest_path.is_symlink()
            or not vmlinux.is_file() or vmlinux.is_symlink()):
        fail("inventory manifest and kernel vmlinux must be regular non-symlink files")
    manifest = strict_object(manifest_path)
    if manifest_path.read_bytes() != canonical(manifest):
        fail("whole-image manifest is not canonical")
    artifact = manifest.get("artifacts", {}).get("entities.ndjson") \
        if isinstance(manifest.get("artifacts"), dict) else None
    inputs = manifest.get("inputs")
    vmlinux_inputs = [item for item in inputs or []
                      if isinstance(item, dict) and item.get("id") == "vmlinux"] \
        if isinstance(inputs, list) else []
    actual_vmlinux = sha256_file(vmlinux)
    actual_entities = sha256_file(path)
    inventory_kind = manifest.get("artifact_kind")
    valid_inventory = (
        inventory_kind == "ebpfos-whole-image-inventory"
        and manifest.get("format_version") == 3
    ) or (
        inventory_kind == "ebpfos-target-source-inventory"
        and manifest.get("format_version") == 1
        and manifest.get("scope") == "selected-exact-kbuild-translation-units"
        and manifest.get("publication_ready") is False
        and manifest.get("classification_complete") is False
    )
    if (not valid_inventory
            or not isinstance(artifact, dict)
            or artifact.get("file") != "entities.ndjson"
            or artifact.get("sha256") != actual_entities
            or artifact.get("bytes") != path.stat().st_size
            or len(vmlinux_inputs) != 1
            or vmlinux_inputs[0].get("sha256") != actual_vmlinux):
        fail("whole-image inventory and Kbuild vmlinux identity mismatch")
    return {"vmlinux_sha256": actual_vmlinux,
            "entities_sha256": actual_entities,
            "manifest_sha256": sha256_file(manifest_path),
            "inventory_kind": inventory_kind}


def inventory_bindings(path: pathlib.Path, functions: Sequence[Mapping[str, Any]],
                       vmlinux_sha256: str) -> dict[str, Any]:
    targets = {item["name"] for item in functions if item["external"]}
    found: dict[str, dict[str, Any]] = {}
    try:
        with path.open("r", encoding="ascii") as source:
            for number, line in enumerate(source, 1):
                value = json.loads(line)
                if not isinstance(value, dict):
                    fail(f"non-object inventory entity at line {number}")
                aliases = value.get("aliases", [])
                if not isinstance(aliases, list):
                    fail(f"malformed inventory aliases at line {number}")
                matches = targets.intersection(aliases)
                for name in matches:
                    if name in found:
                        fail(f"duplicate whole-image entity for {name}")
                    classification = value.get("classification")
                    if (not isinstance(classification, dict)
                            or classification.get("kind") not in {
                                "canonical-bpf",
                                "koperation",
                                "source-recompile-required",
                                "binary-only-unresolved",
                            }
                            or not isinstance(classification.get("lowering"), str)
                            or not isinstance(
                                classification.get("classification_source"), str
                            )
                            or not re.fullmatch(
                                r"sha256:[0-9a-f]{64}",
                                str(classification.get("binding_sha256")),
                            )
                            or not isinstance(classification.get("proof_status"), str)
                            or not SHA_RE.fullmatch(str(value.get("id")))
                            or not SHA_RE.fullmatch(str(value.get("sha256")))
                            or not SHA_RE.fullmatch(str(value.get("source_sha256")))
                            or not isinstance(value.get("address"), int)
                            or not isinstance(value.get("size"), int)
                            or value["size"] <= 0):
                        fail(f"malformed whole-image classification for {name}")
                    if value["source_sha256"] != vmlinux_sha256:
                        fail(f"whole-image entity/vmlinux identity mismatch for {name}")
                    found[name] = {
                        "entity_id": value.get("id"), "entity_sha256": value.get("sha256"),
                        "source_image_sha256": value.get("source_sha256"),
                        "native_classification": classification.get("kind"),
                        "native_proof_status": classification.get("proof_status"),
                        "address": value.get("address"), "size": value.get("size"),
                    }
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SourceComponentError(f"cannot read whole-image entities: {exc}") from exc
    missing = sorted(targets - set(found))
    if missing:
        fail(f"source exports absent from exact whole-image inventory: {missing}")
    return found


def write_header(path: pathlib.Path, manifest: Mapping[str, Any],
                 vectors: Sequence[Mapping[str, Any]]) -> None:
    contract = strict_object(path.parent / "contract.json")
    call = contract["dispatch"]["component_call"]
    rows = []
    for vector in vectors:
        args = list(vector["args"]) + [0] * (6 - len(vector["args"]))
        rows.append("\t{ %dU, %dU, { %s }, %dULL }," % (
            vector["dispatch_slot"], len(vector["args"]) * 8,
            ", ".join(f"{item}ULL" for item in args), vector["expected"],
        ))
    path.write_text("\n".join((
        "/* Deterministically generated by source_component.py. */",
        "#ifndef EBPFOS_SOURCE_COMPONENT_GENERATED_H",
        "#define EBPFOS_SOURCE_COMPONENT_GENERATED_H",
        f'#define EBPFOS_SOURCE_COMPONENT_ID "{manifest["component_id"]}"',
        f'#define EBPFOS_SOURCE_COMPONENT_SOURCE_SHA256 "{manifest["inputs"]["source_sha256"]}"',
        f'#define EBPFOS_SOURCE_COMPONENT_COMMAND_SHA256 "{manifest["inputs"]["command_sha256"]}"',
        f'#define EBPFOS_SOURCE_COMPONENT_IR_SHA256 "{manifest["artifacts"]["source.ll"]["sha256"]}"',
        f'#define EBPFOS_SOURCE_COMPONENT_OBJECT_SHA256 "{manifest["artifacts"]["source-component.bpf.o"]["sha256"]}"',
        f'#define EBPFOS_SOURCE_COMPONENT_CONTRACT_SHA256 "{manifest["artifacts"]["contract.json"]["sha256"]}"',
        f'#define EBPFOS_SOURCE_COMPONENT_VMLINUX_SHA256 "{manifest["inputs"]["kernel_vmlinux_sha256"]}"',
        f'#define EBPFOS_SOURCE_COMPONENT_INVENTORY_SHA256 "{manifest["inputs"]["whole_image_manifest_sha256"]}"',
        f"#define EBPFOS_SOURCE_COMPONENT_EXPORTS {manifest['counts']['exports']}U",
        f"#define EBPFOS_SOURCE_COMPONENT_IMPORTS {manifest['counts']['imports']}U",
        f'#define EBPFOS_SOURCE_COMPONENT_CALL_SECTION "{call["section"]}"',
        f'#define EBPFOS_SOURCE_COMPONENT_CALL_SYMBOL "{CALL_PROGRAM_SYMBOL}"',
        f'#define EBPFOS_SOURCE_COMPONENT_CALL_INTERFACE_SHA256 "{call["interface_sha256"]}"',
        f"#define EBPFOS_SOURCE_COMPONENT_CALL_PROVIDER_TYPE 0x{call['provider_type_id']:016x}ULL",
        f"#define EBPFOS_SOURCE_COMPONENT_CALL_RUNTIME_SCHEMA 0x{call['runtime_schema_u64']:016x}ULL",
        f"#define EBPFOS_SOURCE_COMPONENT_VECTORS {len(vectors)}U",
        "struct ebpfos_source_test_vector { unsigned int method_id; unsigned int input_size;",
        "        unsigned long long args[6]; unsigned long long expected; };",
        "static const struct ebpfos_source_test_vector ebpfos_source_test_vectors[] = {",
        *rows, "};", "#endif", "",
    )), encoding="ascii")


def build(args: argparse.Namespace, output: pathlib.Path) -> dict[str, Any]:
    root = pathlib.Path(args.root).resolve()
    kernel = pathlib.Path(args.kernel).resolve()
    kernel_out = pathlib.Path(args.kernel_out).resolve()
    raw_inputs = [pathlib.Path(value) for value in
                  (args.spec, args.inventory, args.effect_registry, args.donor_manifest)]
    if any(not path.is_file() or path.is_symlink() for path in raw_inputs):
        fail("spec, inventory, effect registry, and donor manifest must be regular non-symlink files")
    spec_path, inventory, effect_path, donor_path = (path.resolve() for path in raw_inputs)
    spec = strict_object(spec_path)
    validate_spec(spec)
    _effects, effect_patterns = effect_registry(effect_path)
    donor = donor_manifest(donor_path)
    source_input = kernel / spec["translation_unit"]["source"]
    command_input = kernel_out / spec["translation_unit"]["command"]
    for path, what in ((source_input, "source"), (command_input, "Kbuild command")):
        if not path.is_file() or path.is_symlink():
            fail(f"{what} must be a regular non-symlink file: {path}")
    source = source_input.resolve()
    command = command_input.resolve()
    try:
        source.relative_to(kernel)
        command.relative_to(kernel_out)
    except ValueError:
        fail("translation-unit input escapes its declared root")
    clang = tool(args.clang)
    llvm_link = tool(args.llvm_link)
    bpftool = tool(args.bpftool)
    codegen_profile = CODEGEN_PROFILES[args.codegen_profile]
    codegen_flags = list(codegen_profile["clang_flags"])
    flags, command_context = parse_saved_command(command, source, kernel_out)
    stage = pathlib.Path(tempfile.mkdtemp(prefix=".source-component-", dir=output.parent))
    try:
        source_ir = stage / "source.ll"
        depfile = stage / "source.d"
        common = [str(clang), "-target", "bpf", "-O2", "-g", *codegen_flags,
                  *flags, "-ffile-prefix-map=" + str(root) + "=/ebpfos",
                  "-ffile-prefix-map=" + str(stage) + "=/ebpfos-source-stage"]
        run([*common, "-S", "-emit-llvm", "-MMD", "-MF", str(depfile),
             str(source), "-o", str(source_ir)], kernel_out, "source LLVM build")
        ir_text = source_ir.read_text(encoding="utf-8")
        functions, globals_, calls, assembly = llvm_entities(ir_text)
        state_globals = [item["name"] for item in globals_ if not item["declaration"]]
        if state_globals:
            fail("source global/state requires typed arena lowering: " +
                 ",".join(sorted(state_globals)))
        defined = {item["name"] for item in functions}
        imports = {item["symbol"]: item for item in spec["imports"]}
        if len(imports) != len(spec["imports"]):
            fail("duplicate generated import declaration")
        external_calls = sorted({item["callee"] for item in calls if item["callee"] not in defined})
        effect_calls: list[dict[str, Any]] = []
        for call in calls:
            if call["callee"] in defined:
                continue
            matches = [item for pattern, item in effect_patterns
                       if pattern.fullmatch(call["callee"])]
            if len(matches) > 1:
                fail(f"ambiguous architecture-effect classification: {call['callee']}")
            if matches:
                effect_calls.append({
                    **call, "effect": matches[0]["effect"],
                    "capability": matches[0]["capability"],
                    "obligation_sha256": stable_id(
                        "llvm-koperation-import-v1", call["callee"], call["ir_sha256"],
                        matches[0]["effect"], matches[0]["capability"],
                        donor["commit"],
                    ),
                })
        effect_names = {item["callee"] for item in effect_calls}
        undeclared = sorted(set(external_calls) - set(imports) - effect_names)
        if undeclared:
            fail(f"unresolved generated import(s): {undeclared}")
        unused_imports = sorted(set(imports) - (set(external_calls) - effect_names))
        if unused_imports:
            fail(f"declared import is not used by translation unit: {unused_imports}")
        bindings = {item["obligation_sha256"]: item for item in spec["koperation_bindings"]}
        if len(bindings) != len(spec["koperation_bindings"]):
            fail("duplicate KOperation binding")
        obligations = assembly + effect_calls
        missing_bindings = sorted(item["obligation_sha256"] for item in obligations
                                  if item["obligation_sha256"] not in bindings)
        if missing_bindings:
            fail("unbound KOperation obligation(s): " + ",".join(missing_bindings))
        if obligations:
            fail("KOperation obligation is bound but canonical source lowering is not yet available")

        exports = []
        for function in functions:
            if not function["external"]:
                continue
            if len(function["argument_types"]) > 6:
                fail(f"{function['name']} exceeds scalar dispatch argument limit")
            exports.append({**function,
                            "dispatch_slot": dispatch_slot(spec["component_id"], function),
                            "classification": "canonical-bpf"})
        if not exports:
            fail("translation unit has no externally visible scalar export")
        slots = [item["dispatch_slot"] for item in exports]
        if len(slots) != len(set(slots)):
            fail("stable dispatch slot collision")
        interface = call_interface(spec["component_id"], exports)
        vectors = []
        export_by_name = {item["name"]: item for item in exports}
        for vector in spec["runtime_vectors"]:
            function = export_by_name.get(vector["export"])
            if function is None or len(vector["args"]) != len(function["argument_types"]):
                fail(f"runtime vector does not bind an exact export: {vector['export']}")
            vectors.append({**vector, "dispatch_slot": function["dispatch_slot"]})
        wrapper = stage / "wrapper.c"
        wrapper.write_text(wrapper_source(spec["component_id"], exports), encoding="ascii")
        wrapper_ir = stage / "wrapper.ll"
        wrapper_abi_flags = [flag for flag in flags
                             if flag in {"-fshort-wchar", "-funsigned-char"}]
        run([str(clang), "-target", "bpf", "-O2", "-g", *codegen_flags,
             *wrapper_abi_flags,
             "-fdebug-compilation-dir=/ebpfos-source-stage",
             "-S", "-emit-llvm", wrapper.name, "-o", wrapper_ir.name],
            stage, "generated dispatch LLVM build")
        linked_ir = stage / "linked.ll"
        run([str(llvm_link), "-S", str(source_ir), str(wrapper_ir), "-o", str(linked_ir)],
            stage, "source/dispatch LLVM link")
        provider_ir = stage / "provider.ll"
        provider_ir.write_text(
            inline_export_ir(linked_ir.read_text(encoding="utf-8"), exports),
            encoding="utf-8",
        )
        object_path = stage / "source-component.bpf.o"
        run([str(clang), "-target", "bpf", "-O2", "-g", *codegen_flags,
             "-c", str(provider_ir), "-o", str(object_path)], stage,
            "canonical BPF ELF build")
        parsed = elf_audit.parse_elf(object_path)
        source_sha = sha256_file(source)
        wrapper_ir_sha = sha256_file(wrapper_ir)
        linked_ir_sha = sha256_file(linked_ir)
        provider_ir_sha = sha256_file(provider_ir)
        object_sha = sha256_file(object_path)
        source_object = {"source_sha256": source_sha, "object_sha256": object_sha}
        section_by_name = parsed["section_by_name"]
        for name in (PROGRAM_SECTION, CALL_PROGRAM_SECTION):
            if name not in section_by_name or not section_by_name[name]["size"]:
                fail(f"generated BPF ELF lacks program section {name}")
        call_section = section_by_name[CALL_PROGRAM_SECTION]
        call_relocations = [item for item in parsed["relocations"]
                            if item["target_index"] == call_section["index"]]
        if call_relocations:
            fail("generated component-call provider retains a subprogram or resource relocation: " +
                 ",".join(sorted(item["symbol"] for item in call_relocations)))
        alloc_sections = {item["index"] for item in parsed["sections"]
                          if item["flags"] & elf_audit.SHF_ALLOC and item["size"]}
        live_symbols = []
        expected_names = defined | {PROGRAM_SYMBOL, CALL_PROGRAM_SYMBOL, "LICENSE"}
        for symbol in parsed["symbols"]:
            if (symbol["section_index"] in alloc_sections and symbol["name"] and
                    symbol["type"] in {elf_audit.STT_FUNC, elf_audit.STT_OBJECT}):
                if symbol["name"] not in expected_names:
                    fail(f"unclassified live BPF symbol: {symbol['name']}")
                origin = "source" if symbol["name"] in defined else "generated"
                live_symbols.append({
                    "id": stable_id("source-bpf-entity-v1", spec["component_id"],
                                    symbol["name"], symbol["value"], symbol["size"]),
                    "name": symbol["name"], "kind": "function" if symbol["type"] == elf_audit.STT_FUNC else "global",
                    "address": symbol["value"], "size": symbol["size"],
                    "classification": "canonical-bpf", "origin": origin,
                    **source_object,
                    "ir_sha256": next((item["ir_sha256"] for item in functions + globals_
                                       if item["name"] == symbol["name"]),
                                      wrapper_ir_sha),
                })
        if not {item["name"] for item in live_symbols}.issuperset(expected_names):
            fail("final BPF ELF dropped or failed to classify a live symbol")
        live_relocations = []
        for relocation in parsed["relocations"]:
            if relocation["target_index"] not in alloc_sections:
                continue
            classification = "canonical-bpf" if relocation["symbol"] in expected_names else \
                "generated-import" if relocation["symbol"] in imports else None
            if classification is None:
                fail(f"unclassified live BPF relocation: {relocation['symbol']}")
            live_relocations.append({**relocation, **source_object,
                                     "classification": classification,
                                     "ir_sha256": linked_ir_sha,
                                     "id": stable_id("source-bpf-relocation-v1",
                                                     relocation["target"], relocation["offset"],
                                                     relocation["type"], relocation["symbol"])})
        btf = run([str(bpftool), "btf", "dump", "file", str(object_path), "format", "raw"],
                  root, "BTF dump")
        for name in expected_names - {"LICENSE"}:
            if not re.search(r"^\[\d+\] FUNC '" + re.escape(name) + r"'", btf, re.MULTILINE):
                fail(f"BTF lacks live function {name}")
        identity = inventory_identity(inventory, kernel_out / "vmlinux")
        native_bindings = inventory_bindings(
            inventory, functions, identity["vmlinux_sha256"]
        )
        dependencies = elf_audit.dependency_paths(depfile, kernel_out)
        depfile.unlink()
        kbuild_text = command.read_bytes()
        config = kernel_out / ".config"
        if not config.is_file():
            fail("kernel output lacks .config")
        contract = {
            "format_version": 1, "artifact_kind": "ebpfos-generated-component-contract",
            "component_id": spec["component_id"], "implementation": "canonical-bpf",
            "exports": [{"name": item["name"], "signature": {
                "return": item["return_type"], "arguments": item["argument_types"]},
                "dispatch_slot": item["dispatch_slot"], "contract": "scalar-call-v1",
                "call_frame": next(method for method in interface["methods"]
                                   if method["method_id"] == item["dispatch_slot"])}
                for item in exports],
            "imports": [{**imports[name], "classification": "generated-import"}
                        for name in external_calls if name in imports],
            "state_schema": [{"name": item["name"], "ir_sha256": item["ir_sha256"],
                              "classification": "canonical-bpf"}
                             for item in globals_ if not item["declaration"]],
            "capabilities": ["compute.scalar"],
            "effects": ["compute.pure"] if not globals_ and not external_calls and not assembly
                       else sorted({effect for item in imports.values() for effect in item["effects"]}),
            "authority": {"native_fallback": "forbidden", "koperation": "binding-required"},
            "dispatch": {
                "kind": "generated-stable-slot-table",
                "verifier_adapter": {"program": PROGRAM_SYMBOL,
                                     "section": PROGRAM_SECTION,
                                     "scope": "xdp-test-run-only"},
                "component_call": {
                    "program": CALL_PROGRAM_SYMBOL,
                    "section": CALL_PROGRAM_SECTION,
                    **interface,
                    "subprogram_strategy": "optimizer-inline-or-fail-closed",
                    "provider_ir_sha256": provider_ir_sha,
                    "publication": "executor-root-generated-binding-required",
                },
                "runtime_model": "generated-root-import-portal-required",
            },
        }
        (stage / "contract.json").write_bytes(canonical(contract))
        effect_by_call = {(item["caller"], item["callee"], item["ir_sha256"]): item
                          for item in effect_calls}
        call_records = []
        for item in calls:
            effect = effect_by_call.get((item["caller"], item["callee"], item["ir_sha256"]))
            call_records.append({
                "kind": "call", **item,
                **source_object,
                "classification": "canonical-bpf" if item["callee"] in defined else
                "koperation" if effect else "generated-import",
                **({"effect": effect["effect"], "capability": effect["capability"],
                    "obligation_sha256": effect["obligation_sha256"],
                    "backend_commit": donor["commit"]} if effect else {}),
            })
        records = {
            "entities.ndjson": b"".join(canonical(item) for item in sorted(live_symbols, key=lambda x: x["id"])),
            "relocations.ndjson": b"".join(canonical(item) for item in sorted(live_relocations, key=lambda x: x["id"])),
            "classifications.ndjson": b"".join(canonical(item) for item in sorted(
                ([{"kind": "function", "name": item["name"], "classification": "canonical-bpf",
                   **source_object, "ir_sha256": item["ir_sha256"]}
                  for item in functions] +
                 [{"kind": "global", "name": item["name"], "classification": "canonical-bpf",
                   **source_object, "ir_sha256": item["ir_sha256"]}
                  for item in globals_] +
                 call_records +
                 [{"kind": "inline-asm", **item, "classification": "koperation",
                   **source_object,
                   "backend_commit": donor["commit"]}
                  for item in assembly]), key=lambda x: canonical(x))),
        }
        for name, data in records.items():
            (stage / name).write_bytes(data)
        artifacts = {}
        for name in ("source.ll", "wrapper.c", "wrapper.ll", "linked.ll", "provider.ll",
                     "source-component.bpf.o", "contract.json", "entities.ndjson",
                     "relocations.ndjson", "classifications.ndjson"):
            artifacts[name] = {"sha256": sha256_file(stage / name),
                               "bytes": (stage / name).stat().st_size}
        manifest = {
            "format_version": FORMAT_VERSION,
            "artifact_kind": "ebpfos-source-component-package",
            "component_id": spec["component_id"],
            "inputs": {
                "source": spec["translation_unit"]["source"],
                "source_sha256": source_sha,
                "command": spec["translation_unit"]["command"],
                "command_sha256": sha256_bytes(kbuild_text),
                "config_sha256": sha256_file(config),
                "spec_sha256": sha256_file(spec_path),
                "source_compiler_sha256": sha256_file(pathlib.Path(__file__).resolve()),
                "effect_registry_sha256": sha256_file(effect_path),
                "koperation_donor_sha256": sha256_file(donor_path),
                "koperation_donor_commit": donor["commit"],
                "codegen_profile": {
                    **codegen_profile,
                    "binding_sha256": sha256_bytes(canonical(codegen_profile)),
                },
                "kernel_out": str(kernel_out.relative_to(root)),
                "kernel_vmlinux_sha256": identity["vmlinux_sha256"],
                "whole_image_entities_sha256": identity["entities_sha256"],
                "whole_image_manifest_sha256": identity["manifest_sha256"],
                "dependencies": [{"path": str(path.relative_to(root)), "sha256": sha256_file(path)}
                                 for path in dependencies],
            },
            "tools": {"clang": sha256_file(clang), "llvm_link": sha256_file(llvm_link),
                      "bpftool": sha256_file(bpftool)},
            "kbuild_context": command_context,
            "artifacts": artifacts,
            "counts": {"functions": len(functions), "globals": len(globals_),
                       "calls": len(calls), "relocations": len(live_relocations),
                       "exports": len(exports), "imports": len(external_calls),
                       "koperation_obligations": len(obligations), "unknown": 0},
            "whole_image_reconciliation": native_bindings,
            "coverage": {"classification_complete": True, "unknown": 0,
                         "ordinary_c": "canonical-bpf",
                         "inline_asm": "koperation-binding-required",
                         "native_fallback": 0, "whole_kernel_claim": False,
                         "roles_closed": 0, "hot_replacement_claim": False,
                         "runtime_vectors": "test-oracle-data-not-component-semantics",
                         "xdp": "verifier-adapter-not-os-dispatch"},
        }
        (stage / "source-component.manifest.json").write_bytes(canonical(manifest))
        write_header(stage / "source-component.generated.h", manifest, vectors)
        manifest["artifacts"]["source-component.generated.h"] = {
            "sha256": sha256_file(stage / "source-component.generated.h"),
            "bytes": (stage / "source-component.generated.h").stat().st_size,
        }
        (stage / "source-component.manifest.json").write_bytes(canonical(manifest))
        if output.exists():
            fail(f"output already exists: {output}")
        stage.rename(output)
        return manifest
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def verify(args: argparse.Namespace) -> dict[str, Any]:
    output = pathlib.Path(args.output).resolve()
    manifest_path = output / "source-component.manifest.json"
    manifest = strict_object(manifest_path)
    if manifest_path.read_bytes() != canonical(manifest):
        fail("source component manifest is not canonical")
    temporary = pathlib.Path(tempfile.mkdtemp(prefix="source-component-verify-"))
    generated = temporary / "package"
    try:
        expected = build(args, generated)
        expected_names = {item.name for item in generated.iterdir()}
        actual_names = {item.name for item in output.iterdir()}
        if expected_names != actual_names:
            fail("source component package file set mismatch")
        for name in expected_names:
            if (generated / name).read_bytes() != (output / name).read_bytes():
                fail(f"source component artifact mismatch: {name}")
        if expected != manifest:
            fail("source component manifest does not match exact rebuild")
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
    parser.add_argument("--effect-registry", required=True)
    parser.add_argument("--donor-manifest", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--clang", default="clang")
    parser.add_argument("--llvm-link", default="llvm-link")
    parser.add_argument("--bpftool", default="bpftool")
    parser.add_argument("--codegen-profile", choices=tuple(CODEGEN_PROFILES),
                        default="portable-v1")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        result = build(args, pathlib.Path(args.output).resolve()) if args.command == "generate" else verify(args)
    except (SourceComponentError, elf_audit.ElfAuditError) as exc:
        print(f"source-component: {exc}", file=sys.stderr)
        return 2
    print("SOURCE_COMPONENT_%s_PASS component=%s functions=%d exports=%d imports=%d "
          "koperation_obligations=%d unknown=%d kernel_vmlinux=%s inventory=%s "
          "codegen_profile=%s native_fallback=0 whole_kernel_claim=NOT_MADE" %
          (args.command.upper(), result["component_id"], result["counts"]["functions"],
           result["counts"]["exports"], result["counts"]["imports"],
           result["counts"]["koperation_obligations"], result["counts"]["unknown"],
           result["inputs"]["kernel_vmlinux_sha256"],
           result["inputs"]["whole_image_manifest_sha256"],
           result["inputs"]["codegen_profile"]["id"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
