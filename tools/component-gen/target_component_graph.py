#!/usr/bin/env python3
"""Link and classify the complete tinyconfig successor component graph.

This stage consumes only authenticated source/KOperation closures.  It links
every portable LLVM module, emits one EM_BPF image, and binds every runtime
relocation to canonical BPF state/code, a generated component/KOperation
provider, an assembly semantic component, or an exact Kbuild linker symbol.
Provider emission, successor verification and root publication remain later
fail-closed gates.
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Mapping, Sequence

import elf_audit
import source_component
import target_koperation_closure
import target_source_closure
import whole_image


FORMAT_VERSION = 1
BINDING_KEYS = {
    "aggregate_component_frame_bindings",
    "canonical_component_imports",
    "context_koperations",
    "i128_component_bindings",
    "indirect_component_portal_bindings",
    "lowered_inline_asm",
    "named_register_koperations",
    "variadic_component_frame_bindings",
    "wide_component_frame_bindings",
}


class ComponentGraphError(ValueError):
    pass


def fail(message: str) -> None:
    raise ComponentGraphError(message)


def load_records(path: pathlib.Path, expected: int | None = None) \
        -> list[dict[str, Any]]:
    records = []
    with path.open("r", encoding="ascii") as source:
        for number, line in enumerate(source, 1):
            value = json.loads(line)
            if source_component.canonical(value).decode("ascii") != line:
                fail(f"non-canonical record at {path.name}:{number}")
            records.append(value)
    if expected is not None and len(records) != expected:
        fail(f"record count differs for {path.name}")
    return records


def tool(value: str) -> pathlib.Path:
    return source_component.tool(value)


def run(command: Sequence[str], cwd: pathlib.Path, what: str) -> None:
    try:
        result = subprocess.run(
            list(command), cwd=cwd, env=elf_audit.controlled_environment(),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except OSError as error:
        fail(f"{what} failed: {error}")
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()
        fail(f"{what} failed: {detail[:4096]}")


def authenticated_source_records(directory: pathlib.Path) \
        -> tuple[dict[str, Any], list[dict[str, Any]]]:
    manifest = target_source_closure.load_canonical(
        directory / "closure.manifest.json")
    artifact = manifest.get("artifacts", {}).get("closure-units.ndjson")
    path = directory / "closure-units.ndjson"
    counts = manifest.get("counts", {})
    if (manifest.get("artifact_kind") != "ebpfos-target-source-closure" or
            manifest.get("format_version") != FORMAT_VERSION or
            manifest.get("classification_complete") is not True or
            counts.get("unlowered_translation_units") != 0 or
            counts.get("unknown") != 0 or counts.get("native_fallback") != 0 or
            not isinstance(artifact, dict) or
            artifact.get("file") != path.name or
            artifact.get("sha256") != source_component.sha256_file(path) or
            artifact.get("bytes") != path.stat().st_size):
        fail("source closure is not an authenticated complete classification")
    records = load_records(path)
    if len(records) != counts["translation_units"]:
        fail("source closure record cardinality differs")
    return manifest, records


def authenticated_koperation_records(directory: pathlib.Path) \
        -> tuple[dict[str, Any], list[dict[str, Any]]]:
    manifest = target_source_closure.load_canonical(
        directory / "closure.manifest.json")
    counts = manifest.get("counts", {})
    if (manifest.get("artifact_kind") != "ebpfos-target-koperation-closure" or
            manifest.get("format_version") != FORMAT_VERSION or
            manifest.get("byte_ownership_complete") is not True or
            manifest.get("semantic_closure_complete") is not True or
            counts.get("unresolved_semantics") != 0 or
            counts.get("unknown") != 0 or counts.get("native_fallback") != 0 or
            counts.get("module_asm_translation_units", 0) == 0 or
            counts.get("generated_koperation_descriptors", 0) == 0 or
            counts.get("intrinsic_koperation_descriptors", 0) == 0):
        fail("KOperation closure does not include complete module-asm semantics")
    artifact = manifest.get("artifacts", {}).get("koperation-units.ndjson")
    path = directory / "koperation-units.ndjson"
    if (not isinstance(artifact, dict) or artifact.get("file") != path.name or
            artifact.get("sha256") != source_component.sha256_file(path) or
            artifact.get("bytes") != path.stat().st_size):
        fail("KOperation unit artifact identity differs")
    return manifest, load_records(path, artifact.get("records"))


def portable_modules(directory: pathlib.Path,
                     records: Sequence[Mapping[str, Any]]) \
        -> list[tuple[Mapping[str, Any], pathlib.Path]]:
    result = []
    accepted = {"canonical-bpf-object", "canonical-bpf-state-object",
                "canonical-zero-runtime-entity"}
    for record in records:
        if record.get("classification") not in accepted:
            continue
        value = record.get("portable_llvm")
        if not isinstance(value, dict):
            fail("admitted C unit lacks portable LLVM")
        path = target_koperation_closure.regular_within(
            directory / value["file"], directory, "portable LLVM module")
        if (source_component.sha256_file(path) != value["sha256"] or
                path.stat().st_size != value["bytes"]):
            fail("portable LLVM module identity differs")
        result.append((record, path))
    result.sort(key=lambda value: value[0]["member"])
    return result


def source_binding_providers(
        records: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[tuple[str, Mapping[str, Any], str]]] = \
        collections.defaultdict(list)
    for record in records:
        for key in sorted(BINDING_KEYS):
            for value in record.get(key, []):
                symbol = value.get("symbol")
                identity = value.get("descriptor_identity")
                if not isinstance(symbol, str) or not symbol:
                    continue
                if not symbol.startswith(("__ebpfos_component_",
                                          "__ebpfos_koperation_")):
                    continue
                if not isinstance(identity, str) or not identity.startswith("sha256:"):
                    fail(f"source binding lacks descriptor identity: {symbol}")
                grouped[symbol].append((identity, value, key))
    result = {}
    for symbol, values in sorted(grouped.items()):
        identities = sorted({value[0] for value in values})
        keys = sorted({value[2] for value in values})
        semantic_descriptors = {
            source_component.canonical({key: item for key, item in value[1].items()
                                        if key != "line"})
            for value in values
        }
        if len(semantic_descriptors) != 1:
            fail(f"provider has conflicting semantic descriptors: {symbol}")
        semantic_descriptor = json.loads(next(iter(semantic_descriptors)))
        is_koperation = symbol.startswith("__ebpfos_koperation_")
        if is_koperation != all("koperation" in key or key == "lowered_inline_asm"
                                for key in keys):
            fail(f"provider kind disagrees for {symbol}")
        result[symbol] = {
            "id": source_component.stable_id(
                "tinyconfig-source-binding-provider-v1", symbol, *identities),
            "symbol": symbol,
            "provider_kind": ("verified-koperation-leaf" if is_koperation else
                              "generated-canonical-bpf-component"),
            "descriptor_identities": identities,
            "binding_kinds": keys,
            "semantic_descriptor": semantic_descriptor,
            "instances": len(values),
            "native_fallback": 0,
            "verifier_admission": "required",
            "instantiation": "required",
        }
    return result


def authenticate_generated_koperations(
        providers: Mapping[str, Mapping[str, Any]],
        koperation_records: Sequence[Mapping[str, Any]]) -> None:
    generated_units = [
        record for record in koperation_records
        if record.get("origin_kind") == "generated-inline-koperation-providers"]
    if len(generated_units) != 1:
        fail("KOperation closure lacks one generated provider unit")
    unit = generated_units[0]
    descriptors = unit.get("generated_koperation_descriptors")
    if (unit.get("classification") != "koperation-semantic-closure" or
            not isinstance(descriptors, list) or not descriptors):
        fail("generated KOperation provider unit is incomplete")
    instantiated = {}
    for descriptor in descriptors:
        if not isinstance(descriptor, dict) or not isinstance(
                descriptor.get("symbol"), str):
            fail("generated KOperation descriptor is malformed")
        symbol = descriptor["symbol"]
        if symbol in instantiated:
            fail(f"generated KOperation symbol is duplicated: {symbol}")
        instantiated[symbol] = descriptor.get(
            "source_semantic_descriptor", descriptor)
    required = {symbol: provider for symbol, provider in providers.items()
                if provider["provider_kind"] == "verified-koperation-leaf"}
    if set(instantiated) != set(required):
        missing = sorted(set(required) - set(instantiated))[:8]
        extra = sorted(set(instantiated) - set(required))[:8]
        fail(f"generated KOperation set differs: missing={missing} extra={extra}")
    for symbol, provider in required.items():
        if source_component.canonical(instantiated[symbol]) != \
                source_component.canonical(provider["semantic_descriptor"]):
            fail(f"generated KOperation semantics differ: {symbol}")


def assembly_candidates(
        records: Sequence[Mapping[str, Any]]) \
        -> dict[str, list[dict[str, Any]]]:
    result: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for record in records:
        for entry in record["entry_points"]:
            result[entry["name"]].append({
                "id": entry["id"], "symbol": entry["name"],
                "provider_kind": "generated-assembly-semantic-component",
                "owner_entity_id": entry["owner_entity_id"],
                "source_unit_id": record.get("source_unit_id", record["id"]),
                "bind": entry["bind"], "native_fallback": 0,
                "verifier_admission": "required", "instantiation": "required",
            })
        for state in record["states"]:
            result[state["name"]].append({
                "id": state["id"], "symbol": state["name"],
                "provider_kind": "successor-owned-assembly-state",
                "source_unit_id": record.get("source_unit_id", record["id"]),
                "bind": state["bind"], "native_fallback": 0,
                "verifier_admission": "not-applicable",
                "instantiation": "required",
            })
    return result


def source_definition_symbols(
        records: Sequence[Mapping[str, Any]]) -> set[str]:
    result = set()
    for record in records:
        for key in ("aggregate_component_frame_bindings",
                    "wide_component_frame_bindings"):
            result.update(value["symbol"] for value in record.get(key, [])
                          if isinstance(value.get("symbol"), str))
        result.update(
            value["symbol"]
            for value in record.get("variadic_component_frame_bindings", [])
            if value.get("kind") == "canonical-variadic-definition" and
            isinstance(value.get("symbol"), str))
    return result


def select_assembly_provider(symbol: str,
                             values: Sequence[Mapping[str, Any]]) \
        -> dict[str, Any]:
    strong = [value for value in values if value["bind"] == whole_image.STB_GLOBAL]
    selected = strong or [value for value in values
                          if value["bind"] == whole_image.STB_WEAK] or list(values)
    identities = {value["id"] for value in selected}
    if len(identities) != 1:
        fail(f"assembly provider is ambiguous for {symbol}: {len(identities)}")
    return dict(selected[0])


def linked_symbol_provider(
        symbol: str, image: whole_image.ElfImage,
        bpf_definitions: Mapping[str, Sequence[Mapping[str, Any]]]) \
        -> dict[str, Any]:
    native = [value for value in image.symbols
              if value["name"] == symbol and
              value["section_index"] not in {whole_image.SHN_UNDEF,
                                             whole_image.SHN_ABS} and
              value["section_index"] < len(image.sections)]
    locations = {(value["section_index"], value["address"], value["size"],
                  value["type"]) for value in native}
    if len(locations) != 1:
        fail(f"native Kbuild linker symbol is absent or ambiguous: {symbol}")
    value = native[0]
    section = image.sections[value["section_index"]]
    alias = symbol.removeprefix("__pi_") if symbol.startswith("__pi_") else None
    alias_values = list(bpf_definitions.get(alias or "", []))
    if alias is not None and len(alias_values) != 1:
        fail(f"Kbuild symbol transform lacks one canonical target: {symbol}")
    return {
        "id": source_component.stable_id(
            "tinyconfig-successor-linker-provider-v1", symbol,
            section["name"], value["address"], value["size"], value["type"],
            alias or "boundary"),
        "symbol": symbol,
        "provider_kind": ("generated-kbuild-symbol-alias" if alias is not None else
                          "generated-successor-linker-symbol"),
        "native_lineage": {
            "section": section["name"], "address": value["address"],
            "size": value["size"], "symbol_type": value["type"],
            "section_address": section["address"],
            "section_bytes": section["size"],
            "section_relative_offset": value["address"] - section["address"],
        },
        "canonical_target": alias_values[0]["id"] if alias_values else None,
        "native_fallback": 0,
        "verifier_admission": "not-applicable",
        "instantiation": "required",
    }


def generate(args: argparse.Namespace) -> dict[str, Any]:
    source_dir = pathlib.Path(args.source_closure).resolve()
    koperation_dir = pathlib.Path(args.koperation_closure).resolve()
    kernel_out = pathlib.Path(args.kernel_out).resolve()
    output = pathlib.Path(args.output).resolve()
    if not output.parent.is_dir() or output.exists():
        fail("component graph output boundary is invalid")
    llvm_link, opt, clang = (tool(args.llvm_link), tool(args.opt), tool(args.clang))
    source_manifest, source_records = authenticated_source_records(source_dir)
    kop_manifest, kop_records = authenticated_koperation_records(koperation_dir)
    if (kop_manifest["inputs"]["source_closure_manifest_sha256"] !=
            source_component.sha256_file(source_dir / "closure.manifest.json")):
        fail("KOperation closure does not bind the source closure")
    modules = portable_modules(source_dir, source_records)
    expected_modules = source_manifest["counts"]["admitted_c_translation_units"]
    if len(modules) != expected_modules:
        fail("portable LLVM module closure cardinality differs")
    vmlinux = target_koperation_closure.regular_within(
        kernel_out / "vmlinux", kernel_out, "tinyconfig vmlinux")
    if source_component.sha256_file(vmlinux) != \
            source_manifest["inputs"]["vmlinux_sha256"]:
        fail("tinyconfig vmlinux identity differs")
    stage = pathlib.Path(tempfile.mkdtemp(
        prefix=".target-component-graph-", dir=output.parent))
    try:
        linked_ir = stage / "successor.whole.ll"
        bpf_object = stage / "successor.whole.bpf.o"
        run([str(llvm_link), "-S", *(str(path) for _, path in modules),
             "-o", str(linked_ir)], stage, "whole successor LLVM link")
        run([str(opt), "-passes=verify", "-disable-output", str(linked_ir)],
            stage, "whole successor LLVM verification")
        run([str(clang), "-target", "bpf", "-O2", "-g", "-Xclang",
             "-disable-llvm-passes", "-c", "-mllvm",
             f"-bpf-stack-size={args.successor_stack_arena_bytes}",
             str(linked_ir), "-o", str(bpf_object)], stage,
            "whole successor BPF code generation")
        parsed = elf_audit.parse_elf(
            bpf_object, allow_duplicate_section_names=True)
        alloc_indices = {value["index"] for value in parsed["sections"]
                         if value["flags"] & elf_audit.SHF_ALLOC and value["size"]}
        executable = [value for value in parsed["sections"]
                      if value["flags"] & elf_audit.SHF_EXECINSTR and value["size"]]
        if not executable or not alloc_indices:
            fail("whole successor BPF object has no live code/state")
        undefined = sorted({value["name"] for value in parsed["symbols"]
                            if value["section_index"] == whole_image.SHN_UNDEF and
                            value["name"]})
        bpf_definitions: dict[str, list[dict[str, Any]]] = \
            collections.defaultdict(list)
        for value in parsed["symbols"]:
            if (not value["name"] or value["section_index"] not in alloc_indices or
                    value["bind"] not in {whole_image.STB_GLOBAL,
                                         whole_image.STB_WEAK}):
                continue
            bpf_definitions[value["name"]].append({
                "id": source_component.stable_id(
                    "tinyconfig-whole-bpf-symbol-v1", value["name"],
                    value["section_index"], value["value"], value["size"],
                    value["type"]),
                **value,
            })
        providers = source_binding_providers(source_records)
        authenticate_generated_koperations(providers, kop_records)
        source_definitions = source_definition_symbols(source_records)
        assembly = assembly_candidates(kop_records)
        with whole_image.ElfImage(vmlinux, "tinyconfig-vmlinux") as native_image:
            for symbol in undefined:
                if symbol in providers:
                    continue
                candidates = assembly.get(symbol, [])
                if candidates:
                    providers[symbol] = select_assembly_provider(symbol, candidates)
                else:
                    if symbol in source_definitions:
                        fail("componentized source definition is absent from the "
                             f"whole BPF image: {symbol}")
                    providers[symbol] = linked_symbol_provider(
                        symbol, native_image, bpf_definitions)
        unknown = sorted(set(undefined) - set(providers))
        if unknown:
            fail("whole successor has unknown providers: " + ",".join(unknown[:20]))
        provider_records = [providers[name] for name in undefined]
        (stage / "providers.ndjson").write_bytes(b"".join(
            source_component.canonical(value) for value in provider_records))
        runtime_relocations = []
        resolved_internal = resolved_external = 0
        for relocation in parsed["relocations"]:
            if relocation["target_index"] not in alloc_indices:
                continue
            symbol = relocation["symbol"]
            if symbol in providers:
                provider_id = providers[symbol]["id"]
                provenance = "generated-external-provider"
                resolved_external += 1
            else:
                provider_id = source_component.stable_id(
                    "tinyconfig-whole-bpf-internal-provider-v1", symbol,
                    relocation["symbol_table_index"], relocation["symbol_index"],
                    relocation["symbol_section_index"],
                    relocation["symbol_value"], relocation["symbol_size"],
                    relocation["symbol_type"])
                provenance = "canonical-bpf-internal"
                resolved_internal += 1
            runtime_relocations.append({
                "id": source_component.stable_id(
                    "tinyconfig-whole-bpf-runtime-relocation-v1",
                    relocation["target_index"], relocation["offset"],
                    relocation["type"], relocation["addend"], symbol, provider_id),
                "target_section_index": relocation["target_index"],
                "target_section": relocation["target"],
                "offset": relocation["offset"], "type": relocation["type"],
                "addend": relocation["addend"],
                "symbol_table_index": relocation["symbol_table_index"],
                "symbol_index": relocation["symbol_index"],
                "symbol_section_index": relocation["symbol_section_index"],
                "symbol_value": relocation["symbol_value"],
                "symbol_size": relocation["symbol_size"],
                "symbol_type": relocation["symbol_type"],
                "symbol_bind": relocation["symbol_bind"],
                "symbol": symbol, "provider_id": provider_id,
                "provenance": provenance, "native_fallback": 0,
                "instantiation": "required",
            })
        runtime_relocations.sort(
            key=lambda value: (value["target_section_index"], value["offset"],
                               value["type"], value["addend"],
                               value["symbol_table_index"], value["symbol_index"],
                               value["id"]))
        (stage / "runtime-relocations.ndjson").write_bytes(b"".join(
            source_component.canonical(value) for value in runtime_relocations))
        sections = [{key: value[key] for key in
                     ("index", "name", "flags", "size", "align")}
                    for value in parsed["sections"]
                    if value["index"] in alloc_indices]
        artifacts = {}
        for name in ("successor.whole.ll", "successor.whole.bpf.o",
                     "providers.ndjson", "runtime-relocations.ndjson"):
            path = stage / name
            artifacts[name] = {
                "file": name, "bytes": path.stat().st_size,
                "sha256": source_component.sha256_file(path),
            }
        artifacts["providers.ndjson"]["records"] = len(provider_records)
        artifacts["runtime-relocations.ndjson"]["records"] = len(runtime_relocations)
        kinds = collections.Counter(value["provider_kind"]
                                    for value in provider_records)
        manifest = {
            "artifact_kind": "ebpfos-target-component-graph",
            "format_version": FORMAT_VERSION,
            "inputs": {
                "generator_sha256": source_component.sha256_file(
                    pathlib.Path(__file__).resolve()),
                "elf_audit_sha256": source_component.sha256_file(
                    pathlib.Path(elf_audit.__file__).resolve()),
                "source_component_sha256": source_component.sha256_file(
                    pathlib.Path(source_component.__file__).resolve()),
                "target_koperation_closure_sha256": source_component.sha256_file(
                    pathlib.Path(target_koperation_closure.__file__).resolve()),
                "target_source_closure_sha256": source_component.sha256_file(
                    pathlib.Path(target_source_closure.__file__).resolve()),
                "whole_image_sha256": source_component.sha256_file(
                    pathlib.Path(whole_image.__file__).resolve()),
                "source_closure_manifest_sha256": source_component.sha256_file(
                    source_dir / "closure.manifest.json"),
                "koperation_closure_manifest_sha256": source_component.sha256_file(
                    koperation_dir / "closure.manifest.json"),
                "vmlinux_sha256": source_component.sha256_file(vmlinux),
                "llvm_link_sha256": source_component.sha256_file(llvm_link),
                "opt_sha256": source_component.sha256_file(opt),
                "clang_sha256": source_component.sha256_file(clang),
                "successor_stack_arena_bytes": args.successor_stack_arena_bytes,
            },
            "counts": {
                "portable_llvm_modules": len(modules),
                "bpf_symbols": len(parsed["symbols"]),
                "bpf_undefined_symbols": len(undefined),
                "allocatable_sections": len(sections),
                "executable_sections": len(executable),
                "elf_relocations": len(parsed["relocations"]),
                "runtime_relocations": len(runtime_relocations),
                "runtime_relocations_internal": resolved_internal,
                "runtime_relocations_external": resolved_external,
                "provider_kinds": dict(sorted(kinds.items())),
                "unresolved_providers": 0,
                "unknown": 0,
                "native_fallback": 0,
            },
            "allocatable_sections": sections,
            "artifacts": artifacts,
            "llvm_link_complete": True,
            "bpf_codegen_complete": True,
            "provider_classification_complete": True,
            "relocation_classification_complete": True,
            "publication_ready": False,
            "execution_ready": False,
            "boundary": {
                "provider_instantiation": "generated provider bodies remain required",
                "relocation_application": "successor-owned linker/loader remains required",
                "verifier_admission": "whole image and generated providers remain required",
                "root_publication": "generated root table remains required",
                "native_fallback": "forbidden",
            },
        }
        (stage / "component-graph.manifest.json").write_bytes(
            source_component.canonical(manifest))
        stage.rename(output)
        return manifest
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-closure", required=True)
    parser.add_argument("--koperation-closure", required=True)
    parser.add_argument("--kernel-out", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--llvm-link", default="/usr/bin/llvm-link-18")
    parser.add_argument("--opt", default="/usr/bin/opt-18")
    parser.add_argument("--clang", default="/usr/bin/clang")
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
    except (ComponentGraphError, target_source_closure.ClosureError,
            target_koperation_closure.KOperationClosureError,
            whole_image.WholeImageError, elf_audit.ElfAuditError,
            OSError, UnicodeError, json.JSONDecodeError) as error:
        print(f"target-component-graph: {error}", file=sys.stderr)
        return 2
    counts = manifest["counts"]
    print("TARGET_COMPONENT_GRAPH_PASS modules=%d sections=%d code_sections=%d "
          "providers=%d runtime_relocations=%d unresolved=0 unknown=0 "
          "native_fallback=0 publication_ready=0 execution_ready=0" % (
              counts["portable_llvm_modules"], counts["allocatable_sections"],
              counts["executable_sections"], counts["bpf_undefined_symbols"],
              counts["runtime_relocations"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
