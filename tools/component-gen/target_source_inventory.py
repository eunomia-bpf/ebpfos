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
import shutil
import sys
import tempfile
from typing import Any, Sequence

import source_component
import whole_image


FORMAT_VERSION = 1
SAVED_OBJECT_RE = re.compile(r"^savedcmd_(?P<object>[^ ]+)\s*:=", re.MULTILINE)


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


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", required=True)
    parser.add_argument("--kernel-out", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--spec", nargs="+", required=True)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        manifest = generate(args, pathlib.Path(args.output).resolve())
    except (TargetSourceError, source_component.SourceComponentError,
            whole_image.WholeImageError) as exc:
        print(f"target-source-inventory: {exc}", file=sys.stderr)
        return 2
    print("TARGET_SOURCE_INVENTORY_PASS components=%d entities=%d "
          "publication_ready=false whole_target_claim=NOT_MADE" %
          (manifest["counts"]["components"], manifest["counts"]["entities"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
