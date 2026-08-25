#!/usr/bin/env python3
"""Bind selected target-tiny Kbuild translation units to exact native entities.

This is a source-compiler input index, not a whole-image or publication claim.
It extracts every externally visible function from each selected exact Kbuild
object and binds it to the corresponding symbol bytes in the exact target
vmlinux.  The native entity remains source-recompile-required until the source
compiler emits its canonical-BPF package.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Sequence

import source_component
import whole_image


FORMAT_VERSION = 1
SAVED_OBJECT_RE = re.compile(r"^savedcmd_(?P<object>[^ ]+)\s*:=", re.MULTILINE)
SOURCE_RE = re.compile(r"^source_[^ ]+\s*:=\s*(?P<source>[^\n]+)$", re.MULTILINE)


class TargetSourceError(ValueError):
    """A deterministic target source-index failure."""


def fail(message: str) -> None:
    raise TargetSourceError(message)


def regular(path: pathlib.Path, what: str) -> pathlib.Path:
    resolved = path.resolve()
    if not resolved.is_file() or path.is_symlink():
        fail(f"{what} must be a regular non-symlink file: {path}")
    return resolved


def within(path: pathlib.Path, root: pathlib.Path, what: str) -> pathlib.Path:
    resolved = regular(path, what)
    try:
        resolved.relative_to(root)
    except ValueError:
        fail(f"{what} escapes its declared root: {path}")
    return resolved


def object_from_command(command: pathlib.Path, kernel_out: pathlib.Path) -> pathlib.Path:
    try:
        text = command.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise TargetSourceError(f"cannot read Kbuild command {command}: {exc}") from exc
    matches = SAVED_OBJECT_RE.findall(text)
    if len(matches) != 1:
        fail(f"Kbuild command must name exactly one output object: {command}")
    return within(kernel_out / matches[0], kernel_out, "Kbuild object")


def source_from_command(command: pathlib.Path, kernel: pathlib.Path,
                        kernel_out: pathlib.Path,
                        seen: set[pathlib.Path] | None = None) \
        -> tuple[pathlib.Path, str, pathlib.Path, list[pathlib.Path]]:
    if seen is None:
        seen = set()
    if command in seen:
        fail(f"cyclic Kbuild object derivation: {command}")
    seen.add(command)
    try:
        text = command.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise TargetSourceError(f"cannot read Kbuild command {command}: {exc}") from exc
    matches = SOURCE_RE.findall(text)
    if len(matches) == 1:
        raw = pathlib.Path(matches[0].strip())
        candidates = [raw] if raw.is_absolute() else [kernel_out / raw, kernel / raw]
        for candidate in candidates:
            resolved = candidate.resolve()
            if not resolved.is_file() or candidate.is_symlink():
                continue
            for root, owner in ((kernel, "kernel-source"),
                                (kernel_out, "generated-kbuild-source")):
                try:
                    resolved.relative_to(root)
                except ValueError:
                    continue
                return resolved, owner, command, [command]
        fail(f"Kbuild source escapes the source/build roots or is absent: {raw}")
    if matches:
        fail(f"Kbuild command names multiple sources: {command}")
    saved = [line.split(":=", 1)[1].strip() for line in text.splitlines()
             if line.startswith("savedcmd_") and ":=" in line]
    if len(saved) != 1:
        fail(f"derived Kbuild command lacks one saved command: {command}")
    try:
        arguments = shlex.split(saved[0])
    except ValueError as exc:
        raise TargetSourceError(f"malformed derived Kbuild command: {command}") from exc
    output = object_from_command(command, kernel_out)
    inputs = []
    for argument in arguments:
        raw = pathlib.Path(argument)
        if raw.suffix != ".o":
            continue
        candidate = raw if raw.is_absolute() else kernel_out / raw
        resolved = candidate.resolve()
        if resolved != output and resolved.is_file():
            inputs.append(resolved)
    inputs = sorted(set(inputs))
    if len(inputs) != 1:
        fail(f"derived Kbuild object does not have one object input: {command}")
    child = inputs[0]
    child_command = child.parent / ("." + child.name + ".cmd")
    child_command = within(child_command, kernel_out, "derived Kbuild input command")
    source, owner, compile_command, chain = source_from_command(
        child_command, kernel, kernel_out, seen)
    return source, owner, compile_command, [command, *chain]


def archive_members(kernel_out: pathlib.Path, ar: str) -> list[pathlib.Path]:
    archive = regular(kernel_out / "vmlinux.a", "Kbuild vmlinux archive")
    try:
        result = subprocess.run([ar, "t", str(archive)], check=True, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = exc.stderr.strip() if isinstance(exc, subprocess.CalledProcessError) else str(exc)
        raise TargetSourceError(f"cannot enumerate Kbuild vmlinux archive: {detail}") from exc
    members = []
    seen = set()
    for line in result.stdout.splitlines():
        raw = pathlib.Path(line)
        if not line:
            fail("empty vmlinux archive member")
        if raw.is_absolute():
            try:
                member = raw.resolve().relative_to(kernel_out)
            except ValueError:
                fail(f"vmlinux archive member escapes Kbuild output: {line!r}")
        else:
            member = raw
        if (".." in member.parts or member.suffix != ".o"):
            fail(f"unsafe or unsupported vmlinux archive member: {line!r}")
        value = member.as_posix()
        if value in seen:
            fail(f"duplicate vmlinux archive member: {value}")
        seen.add(value)
        regular(kernel_out / member, "linked Kbuild object")
        members.append(member)
    if not members:
        fail("Kbuild vmlinux archive is empty")
    return members


def linked_unit(member: pathlib.Path, kernel: pathlib.Path,
                kernel_out: pathlib.Path) -> dict[str, Any]:
    command = member.parent / ("." + member.name + ".cmd")
    command_path = within(kernel_out / command, kernel_out, "Kbuild command")
    object_path = within(kernel_out / member, kernel_out, "Kbuild object")
    source, source_owner, compile_command, command_chain = source_from_command(
        command_path, kernel, kernel_out)
    suffix = source.suffix.lower()
    if suffix == ".c":
        lowering = "source-llvm-required"
        language = "c"
    elif suffix in {".s", ".S"} or source.suffix == ".S":
        lowering = "verified-koperation-required"
        language = "assembly"
    else:
        fail(f"linked Kbuild source has unsupported language: {source}")
    # Clang may emit multiple same-named input sections with different flags
    # into one relocatable Kbuild object (for example writable and read-only
    # .init.data).  Symbol ownership is unambiguous by section index, and this
    # inventory never resolves relocations by section name.
    with whole_image.ElfImage(
            object_path, member.as_posix(),
            allow_duplicate_section_names=True) as image:
        functions = sorted(
            ({"bind": symbol["bind"], "name": symbol["name"],
              "section": image.sections[symbol["section_index"]]["name"],
              "size": symbol["size"]}
             for symbol in image.symbols
             if symbol["type"] == whole_image.STT_FUNC and symbol["size"] and
             symbol["section_index"] < len(image.sections) and symbol["name"]),
            key=lambda item: (item["name"], item["section"], item["size"]),
        )
        states = sorted(
            ({"bind": symbol["bind"], "name": symbol["name"],
              "section": image.sections[symbol["section_index"]]["name"],
              "size": symbol["size"]}
             for symbol in image.symbols
             if symbol["type"] == whole_image.STT_OBJECT and symbol["size"] and
             symbol["section_index"] < len(image.sections) and symbol["name"]),
            key=lambda item: (item["name"], item["section"], item["size"]),
        )
        relocations = len(image.relocations)
    source_root = kernel if source_owner == "kernel-source" else kernel_out
    return {
        "id": whole_image.stable_id("target-kbuild-unit-v1", member.as_posix(),
                                    whole_image.sha256_file(object_path)),
        "member": member.as_posix(),
        "command": compile_command.relative_to(kernel_out).as_posix(),
        "command_sha256": whole_image.sha256_file(compile_command),
        "derivation_commands": [
            {"file": item.relative_to(kernel_out).as_posix(),
             "sha256": whole_image.sha256_file(item)}
            for item in command_chain
        ],
        "source": source.relative_to(source_root).as_posix(),
        "source_owner": source_owner,
        "source_sha256": whole_image.sha256_file(source),
        "object_sha256": whole_image.sha256_file(object_path),
        "language": language,
        "lowering": lowering,
        "functions": functions,
        "states": states,
        "relocations": relocations,
        "publication_ready": False,
    }


def function_symbols(image: whole_image.ElfImage) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for symbol in image.symbols:
        if (symbol["type"] != whole_image.STT_FUNC or not symbol["size"]
                or symbol["bind"] not in {whole_image.STB_GLOBAL, whole_image.STB_WEAK}
                or symbol["section_index"] >= len(image.sections)):
            continue
        if not symbol["name"] or symbol["name"] in result:
            fail(f"duplicate externally visible function symbol: {symbol['name']}")
        result[symbol["name"]] = symbol
    return result


def entity(vmlinux: whole_image.ElfImage, symbol: dict[str, Any],
           provenance: dict[str, str]) -> dict[str, Any]:
    section = vmlinux.sections[symbol["section_index"]]
    native = vmlinux.bytes_at(section, symbol["address"], symbol["size"])
    result = {
        "id": whole_image.stable_id("target-source-function-v1", vmlinux.image_id,
                                    section["name"], symbol["address"], symbol["size"]),
        "image": vmlinux.image_id,
        "source_sha256": whole_image.sha256_file(vmlinux.path),
        "kind": "function",
        "section": section["name"],
        "address": symbol["address"],
        "size": symbol["size"],
        "sha256": whole_image.sha256_bytes(native),
        "aliases": [symbol["name"]],
        "btf_ids": [],
        "root_kinds": [],
        "classification": {
            "kind": "source-recompile-required",
            "lowering": "source-llvm-first",
            "proof_status": "source-component-binding-required",
            "classification_source": "exact-target-kbuild-object-v1",
            "effects": ["code.execute"],
            "capabilities": ["image.execute"],
            "provenance": {
                "elf_machine": "x86_64",
                "source_binding": "exact-kbuild-object",
                **provenance,
            },
        },
    }
    return whole_image.bind_entity_classification(result)


def generate(args: argparse.Namespace, output: pathlib.Path) -> dict[str, Any]:
    kernel = pathlib.Path(args.kernel).resolve()
    kernel_out = pathlib.Path(args.kernel_out).resolve()
    vmlinux_path = regular(kernel_out / "vmlinux", "target vmlinux")
    specs = [regular(pathlib.Path(item), "component spec") for item in args.spec]
    if not specs:
        fail("at least one component spec is required")
    stage = pathlib.Path(tempfile.mkdtemp(prefix=".target-source-", dir=output.parent))
    try:
        records: list[dict[str, Any]] = []
        inputs: list[dict[str, Any]] = [{
            "id": "vmlinux", "file": str(vmlinux_path),
            "sha256": whole_image.sha256_file(vmlinux_path),
        }]
        seen: set[str] = set()
        with whole_image.ElfImage(vmlinux_path, "vmlinux") as vmlinux:
            linked = function_symbols(vmlinux)
            for spec_path in specs:
                spec = source_component.strict_object(spec_path)
                source_component.validate_spec(spec)
                source = within(kernel / spec["translation_unit"]["source"], kernel,
                                "translation-unit source")
                command = within(kernel_out / spec["translation_unit"]["command"],
                                 kernel_out, "Kbuild command")
                object_path = object_from_command(command, kernel_out)
                provenance = {
                    "component_id": spec["component_id"],
                    "source_sha256": whole_image.sha256_file(source),
                    "command_sha256": whole_image.sha256_file(command),
                    "object_sha256": whole_image.sha256_file(object_path),
                    "spec_sha256": whole_image.sha256_file(spec_path),
                }
                with whole_image.ElfImage(object_path, spec["component_id"]) as obj:
                    selected = function_symbols(obj)
                if not selected:
                    fail(f"selected Kbuild object has no external function: {object_path}")
                for name in sorted(selected):
                    symbol = linked.get(name)
                    if symbol is None:
                        fail(f"target vmlinux lacks selected Kbuild function: {name}")
                    record = entity(vmlinux, symbol, provenance)
                    if record["id"] in seen:
                        fail(f"duplicate target source entity: {name}")
                    seen.add(record["id"])
                    records.append(record)
                inputs.extend((
                    {"id": f"source:{spec['component_id']}", "file": str(source),
                     "sha256": provenance["source_sha256"]},
                    {"id": f"command:{spec['component_id']}", "file": str(command),
                     "sha256": provenance["command_sha256"]},
                    {"id": f"object:{spec['component_id']}", "file": str(object_path),
                     "sha256": provenance["object_sha256"]},
                ))
        records.sort(key=lambda item: item["id"])
        entities = b"".join(whole_image.canonical_bytes(item) for item in records)
        (stage / "entities.ndjson").write_bytes(entities)
        manifest = {
            "artifact_kind": "ebpfos-target-source-inventory",
            "format_version": FORMAT_VERSION,
            "scope": "selected-exact-kbuild-translation-units",
            "publication_ready": False,
            "classification_complete": False,
            "inputs": sorted(inputs, key=lambda item: item["id"]),
            "counts": {"entities": len(records), "components": len(specs)},
            "artifacts": {"entities.ndjson": {
                "file": "entities.ndjson",
                "sha256": whole_image.sha256_bytes(entities),
                "bytes": len(entities),
                "records": len(records),
            }},
        }
        (stage / "whole-image.manifest.json").write_bytes(
            whole_image.canonical_bytes(manifest))
        if output.exists():
            fail(f"output already exists: {output}")
        stage.rename(output)
        return manifest
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def generate_all(args: argparse.Namespace, output: pathlib.Path) -> dict[str, Any]:
    kernel = pathlib.Path(args.kernel).resolve()
    kernel_out = pathlib.Path(args.kernel_out).resolve()
    vmlinux_path = regular(kernel_out / "vmlinux", "target vmlinux")
    config_path = regular(kernel_out / ".config", "resolved Kbuild config")
    archive_path = regular(kernel_out / "vmlinux.a", "Kbuild vmlinux archive")
    stage = pathlib.Path(tempfile.mkdtemp(prefix=".target-source-all-",
                                          dir=output.parent))
    try:
        units = [linked_unit(member, kernel, kernel_out)
                 for member in archive_members(kernel_out, args.ar)]
        units.sort(key=lambda item: item["member"])
        unit_bytes = b"".join(whole_image.canonical_bytes(item) for item in units)
        (stage / "translation-units.ndjson").write_bytes(unit_bytes)
        counts = {
            "translation_units": len(units),
            "c_translation_units": sum(item["language"] == "c" for item in units),
            "assembly_translation_units": sum(
                item["language"] == "assembly" for item in units),
            "functions": sum(len(item["functions"]) for item in units),
            "state_symbols": sum(len(item["states"]) for item in units),
            "relocations": sum(item["relocations"] for item in units),
            "canonical_bpf": 0,
            "koperation": 0,
            "unknown": 0,
        }
        if (counts["c_translation_units"] +
                counts["assembly_translation_units"] != len(units) or
                not counts["c_translation_units"] or
                not counts["assembly_translation_units"] or
                not counts["functions"]):
            fail("complete Kbuild source closure has an empty classification")
        manifest = {
            "artifact_kind": "ebpfos-target-source-inventory",
            "format_version": FORMAT_VERSION,
            "scope": "complete-linked-kbuild-vmlinux-archive",
            "publication_ready": False,
            "classification_complete": False,
            "inputs": [
                {"id": "config", "file": ".config",
                 "sha256": whole_image.sha256_file(config_path)},
                {"id": "vmlinux", "file": "vmlinux",
                 "sha256": whole_image.sha256_file(vmlinux_path)},
                {"id": "vmlinux-archive", "file": "vmlinux.a",
                 "sha256": whole_image.sha256_file(archive_path)},
            ],
            "counts": counts,
            "artifacts": {"translation-units.ndjson": {
                "file": "translation-units.ndjson",
                "sha256": whole_image.sha256_bytes(unit_bytes),
                "bytes": len(unit_bytes),
                "records": len(units),
            }},
            "boundary": {
                "ordinary_c": "source-llvm-required",
                "assembly": "verified-koperation-required",
                "runtime": "no component publication or successor execution claim",
                "native_fallback": 0,
            },
        }
        (stage / "whole-image.manifest.json").write_bytes(
            whole_image.canonical_bytes(manifest))
        if output.exists():
            fail(f"output already exists: {output}")
        stage.rename(output)
        return manifest
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", required=True)
    parser.add_argument("--kernel-out", required=True)
    parser.add_argument("--output", required=True)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--spec", nargs="+")
    selection.add_argument("--all-kbuild", action="store_true")
    parser.add_argument("--ar", default="ar")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        manifest = (generate_all(args, pathlib.Path(args.output).resolve())
                    if args.all_kbuild else
                    generate(args, pathlib.Path(args.output).resolve()))
    except (TargetSourceError, source_component.SourceComponentError,
            whole_image.WholeImageError) as exc:
        print(f"target-source-inventory: {exc}", file=sys.stderr)
        return 2
    if args.all_kbuild:
        counts = manifest["counts"]
        print("TARGET_SOURCE_INVENTORY_PASS scope=complete-linked-kbuild "
              "translation_units=%d c=%d assembly=%d functions=%d states=%d "
              "relocations=%d canonical_bpf=0 koperation=0 unknown=0 "
              "publication_ready=false" %
              (counts["translation_units"], counts["c_translation_units"],
               counts["assembly_translation_units"], counts["functions"],
               counts["state_symbols"], counts["relocations"]))
    else:
        print("TARGET_SOURCE_INVENTORY_PASS components=%d entities=%d "
              "publication_ready=false whole_target_claim=NOT_MADE" %
              (manifest["counts"]["components"], manifest["counts"]["entities"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
