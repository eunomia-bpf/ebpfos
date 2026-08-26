#!/usr/bin/env python3
"""Generate policy-free cross-ISA portals for the successor load image."""

from __future__ import annotations

import argparse
import collections
import json
import pathlib
import shutil
import struct
import sys
import tempfile
from typing import Any, Mapping, Sequence

import source_component
import target_component_graph
import target_component_providers
import target_source_closure
import whole_image


FORMAT_VERSION = 1
BPF_CALL = 0x85
BPF_EXIT = 0x95
SUCCESSOR_PORTAL_SRC_REG = 0xF


class PortalError(ValueError):
    pass


def fail(message: str) -> None:
    raise PortalError(message)


def load_records(directory: pathlib.Path, manifest: Mapping[str, Any],
                 name: str) -> list[dict[str, Any]]:
    artifact = manifest.get("artifacts", {}).get(name)
    path = directory / name
    if (not isinstance(artifact, dict) or artifact.get("file") != name or
            artifact.get("sha256") != source_component.sha256_file(path) or
            artifact.get("bytes") != path.stat().st_size):
        fail(f"successor image artifact identity differs: {name}")
    return target_component_graph.load_records(path, artifact.get("records"))


def authenticated_image(directory: pathlib.Path, graph_sha: str) \
        -> tuple[dict[str, Any], dict[str, list[dict[str, Any]]]]:
    manifest = target_source_closure.load_canonical(
        directory / "successor-load-image.manifest.json")
    counts = manifest.get("counts", {})
    if (manifest.get("artifact_kind") != "ebpfos-target-successor-load-image" or
            manifest.get("format_version") != FORMAT_VERSION or
            manifest.get("load_image_pack_complete") is not True or
            manifest.get("runtime_section_layout_complete") is not True or
            manifest.get("linker_provider_instantiation_complete") is not True or
            counts.get("remaining_providers") != 0 or
            counts.get("unknown") != 0 or counts.get("native_fallback") != 0 or
            manifest.get("inputs", {}).get(
                "component_graph_manifest_sha256") != graph_sha):
        fail("successor load image is incomplete or not bound to graph")
    names = (
        "load-relocations.ndjson", "load-symbols.ndjson",
        "koperation-load-relocations.ndjson",
        "koperation-load-symbols.ndjson",
        "assembly-load-relocations.ndjson", "assembly-load-symbols.ndjson",
        "runtime-section-layout.ndjson", "linker-provider-instances.ndjson",
    )
    return manifest, {name: load_records(directory, manifest, name)
                      for name in names}


def symbol_runtime_offsets(
        records: Mapping[str, Sequence[Mapping[str, Any]]]) \
        -> tuple[dict[str, list[dict[str, Any]]], dict[str, dict[str, Any]]]:
    layout = {value["load_section_id"]: value
              for value in records["runtime-section-layout.ndjson"]}
    by_name: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    by_id = {}
    for name in ("load-symbols.ndjson", "koperation-load-symbols.ndjson",
                 "assembly-load-symbols.ndjson"):
        for value in records[name]:
            section = layout.get(value["section_id"])
            if section is None:
                fail(f"portal target lacks runtime layout: {value['name']}")
            resolved = {**value, "virtual_offset":
                        section["virtual_offset"] + value["section_offset"]}
            if value["name"]:
                by_name[value["name"]].append(resolved)
            by_id[value["id"]] = resolved
    return by_name, by_id


def unique_symbol(values: Mapping[str, Sequence[Mapping[str, Any]]],
                  name: str, what: str) -> Mapping[str, Any]:
    candidates = list(values.get(name, []))
    external = [value for value in candidates if value["bind"] in {1, 2}]
    selected = external if external else candidates
    identities = {value["id"] for value in selected}
    if len(identities) != 1:
        fail(f"{what} target is absent or ambiguous: {name}")
    return selected[0]


def bpf_instruction(code: int, registers: int, offset: int, immediate: int) -> bytes:
    return struct.pack("<BBhi", code, registers, offset, immediate)


def generate(args: argparse.Namespace) -> dict[str, Any]:
    graph_dir = pathlib.Path(args.component_graph).resolve()
    image_dir = pathlib.Path(args.successor_image).resolve()
    output = pathlib.Path(args.output).resolve()
    if not output.parent.is_dir() or output.exists():
        fail("portal output boundary is invalid")
    graph_manifest, graph_providers = target_component_providers.authenticated_graph(
        graph_dir)
    graph_sha = source_component.sha256_file(
        graph_dir / "component-graph.manifest.json")
    image_manifest, image_records = authenticated_image(image_dir, graph_sha)
    providers_by_id = {value["id"]: value for value in graph_providers}
    symbols_by_name, symbols_by_id = symbol_runtime_offsets(image_records)
    linker_by_provider = {
        value["provider_id"]: value
        for value in image_records["linker-provider-instances.ndjson"]}

    requests: dict[tuple[str, str], dict[str, Any]] = {}
    for relocation in image_records["load-relocations.ndjson"]:
        if relocation["provenance"] != "classified-successor-provider":
            continue
        provider = providers_by_id.get(relocation["provider_id"])
        if provider is None:
            fail("BPF relocation provider identity is absent")
        kind = provider["provider_kind"]
        if kind not in {"verified-koperation-leaf",
                        "generated-assembly-semantic-component"}:
            continue
        target = unique_symbol(symbols_by_name, provider["symbol"],
                               "BPF cross-ISA portal")
        key = ("bpf-to-native", provider["id"])
        request = requests.setdefault(key, {
            "direction": "bpf-to-native", "provider": provider,
            "target_id": target["id"],
            "target_virtual_offset": target["virtual_offset"],
            "target_symbol": target["name"], "relocation_ids": [],
        })
        request["relocation_ids"].append(relocation["id"])

    native_direct = []
    for artifact in ("koperation-load-relocations.ndjson",
                     "assembly-load-relocations.ndjson"):
        for relocation in image_records[artifact]:
            provenance = relocation["provenance"]
            if provenance.startswith(("generated-cross-isa-canonical-bpf-portal",
                                      "generated-kbuild-pi-canonical-bpf-portal")):
                target = symbols_by_id.get(relocation["provider_id"])
                if target is None:
                    fail("native-to-BPF portal target identity is absent")
                key = ("native-to-bpf", target["id"])
                request = requests.setdefault(key, {
                    "direction": "native-to-bpf", "provider": None,
                    "target_id": target["id"],
                    "target_virtual_offset": target["virtual_offset"],
                    "target_symbol": target["name"], "relocation_ids": [],
                })
                request["relocation_ids"].append(relocation["id"])
            elif provenance == "generated-successor-canonical-state-direct":
                target = symbols_by_id.get(relocation["provider_id"])
                if (target is None or
                        target.get("symbol_type") != whole_image.STT_OBJECT):
                    fail("native canonical state target identity is absent")
                native_direct.append({
                    "id": relocation["id"],
                    "provider_id": relocation["provider_id"],
                    "symbol": relocation["symbol"],
                    "target_symbol_id": target["id"],
                    "target_virtual_offset": target["virtual_offset"],
                    "resolution": "successor-canonical-state-direct",
                })
            elif provenance == "classified-successor-provider-portal":
                provider = providers_by_id.get(relocation["provider_id"])
                if provider is None:
                    target = unique_symbol(
                        symbols_by_name, relocation["symbol"],
                        "closure-native direct relocation")
                    native_direct.append({
                        "id": relocation["id"],
                        "provider_id": relocation["provider_id"],
                        "symbol": relocation["symbol"],
                        "target_symbol_id": target["id"],
                        "target_virtual_offset": target["virtual_offset"],
                        "resolution": "same-isa-successor-direct",
                    })
                    continue
                if provider["provider_kind"] in {
                        "generated-assembly-semantic-component",
                        "verified-koperation-leaf"}:
                    target = unique_symbol(symbols_by_name, provider["symbol"],
                                           "native direct relocation")
                    native_direct.append({
                        "id": relocation["id"], "provider_id": provider["id"],
                        "symbol": provider["symbol"],
                        "target_symbol_id": target["id"],
                        "target_virtual_offset": target["virtual_offset"],
                        "resolution": "same-isa-successor-direct",
                    })
                elif provider["id"] in linker_by_provider:
                    native_direct.append({
                        "id": relocation["id"], "provider_id": provider["id"],
                        "symbol": provider["symbol"],
                        "linker_instance_id": linker_by_provider[provider["id"]]["id"],
                        "resolution": "successor-linker-instance",
                    })
                else:
                    fail("classified native relocation is not instantiable")

    ordered = [requests[key] for key in sorted(requests)]
    stage = pathlib.Path(tempfile.mkdtemp(prefix=".target-successor-portals-",
                                          dir=output.parent))
    try:
        bpf = bytearray()
        x86 = bytearray()
        portal_records = []
        for index, request in enumerate(ordered):
            provider = request["provider"]
            descriptor = (provider.get("semantic_descriptor")
                          if provider is not None else None)
            descriptor_id = (provider.get("descriptor_identities", [provider["id"]])
                             if provider is not None else [request["target_id"]])
            if request["direction"] == "bpf-to-native":
                offset = len(bpf)
                bpf.extend(bpf_instruction(
                    BPF_CALL, SUCCESSOR_PORTAL_SRC_REG << 4, 0, index))
                bpf.extend(bpf_instruction(BPF_EXIT, 0, 0, 0))
                encoding = bpf[offset:]
                arena = "successor-bpf-portal-rx"
            else:
                while len(x86) & 7:
                    x86.append(0x90)
                offset = len(x86)
                x86.extend(b"\x0f\x0b")
                x86.extend(index.to_bytes(4, "little"))
                x86.append(0xC3)
                encoding = x86[offset:]
                arena = "successor-x86-portal-rx"
            portal_records.append({
                "id": source_component.stable_id(
                    "tinyconfig-successor-cross-isa-portal-v1", index,
                    request["direction"], request["target_id"],
                    *descriptor_id, source_component.sha256_bytes(encoding)),
                "index": index, "direction": request["direction"],
                "provider_id": provider["id"] if provider is not None else None,
                "provider_kind": (provider["provider_kind"]
                                  if provider is not None else "canonical-bpf"),
                "descriptor_identities": descriptor_id,
                "semantic_descriptor": descriptor,
                "target_symbol_id": request["target_id"],
                "target_symbol": request["target_symbol"],
                "target_virtual_offset": request["target_virtual_offset"],
                "relocation_ids": sorted(set(request["relocation_ids"])),
                "portal_arena": arena, "portal_offset": offset,
                "bytes": len(encoding),
                "sha256": source_component.sha256_bytes(encoding),
                "executor": "one-policy-free-successor-root-executor",
                "verifier_admission": "required", "native_fallback": 0,
            })
        (stage / "bpf-portals.bin").write_bytes(bpf)
        (stage / "x86-portals.bin").write_bytes(x86)
        (stage / "portal-table.ndjson").write_bytes(b"".join(
            source_component.canonical(value) for value in portal_records))
        native_direct.sort(key=lambda value: value["id"])
        (stage / "native-direct-relocations.ndjson").write_bytes(b"".join(
            source_component.canonical(value) for value in native_direct))
        artifacts = {}
        for name, records in (("bpf-portals.bin", None),
                              ("x86-portals.bin", None),
                              ("portal-table.ndjson", len(portal_records)),
                              ("native-direct-relocations.ndjson",
                               len(native_direct))):
            path = stage / name
            artifacts[name] = {"file": name, "bytes": path.stat().st_size,
                               "sha256": source_component.sha256_file(path)}
            if records is not None:
                artifacts[name]["records"] = records
        directions = collections.Counter(value["direction"]
                                         for value in portal_records)
        manifest = {
            "artifact_kind": "ebpfos-target-successor-portal-closure",
            "format_version": FORMAT_VERSION,
            "inputs": {
                "generator_sha256": source_component.sha256_file(
                    pathlib.Path(__file__).resolve()),
                "source_component_sha256": source_component.sha256_file(
                    pathlib.Path(source_component.__file__).resolve()),
                "component_graph_manifest_sha256": graph_sha,
                "successor_image_manifest_sha256": source_component.sha256_file(
                    image_dir / "successor-load-image.manifest.json"),
            },
            "counts": {
                "portals": len(portal_records),
                "portal_directions": dict(sorted(directions.items())),
                "native_direct_relocations": len(native_direct),
                "unknown": 0, "native_fallback": 0,
            },
            "artifacts": artifacts,
            "portal_generation_complete": True,
            "descriptor_identity_complete": True,
            "executor_implementation_required": True,
            "verifier_admission_required": True,
            "publication_ready": False, "execution_ready": False,
            "boundary": {
                "executor": "one generated policy-free root executor required",
                "verification": "successor verifier admission required",
                "publication": "transactional root publication required",
                "native_fallback": "forbidden",
            },
        }
        (stage / "portal-closure.manifest.json").write_bytes(
            source_component.canonical(manifest))
        stage.rename(output)
        return manifest
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--component-graph", required=True)
    parser.add_argument("--successor-image", required=True)
    parser.add_argument("--output", required=True)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    try:
        manifest = generate(parse_args(sys.argv[1:] if argv is None else argv))
    except (PortalError, target_component_graph.ComponentGraphError,
            target_component_providers.ProviderError,
            target_source_closure.ClosureError,
            OSError, UnicodeError, json.JSONDecodeError) as error:
        print(f"target-successor-portals: {error}", file=sys.stderr)
        return 2
    counts = manifest["counts"]
    print("TARGET_SUCCESSOR_PORTALS_PASS portals=%d bpf_to_native=%d "
          "native_to_bpf=%d native_direct=%d unknown=0 native_fallback=0 "
          "publication_ready=0 execution_ready=0" % (
              counts["portals"],
              counts["portal_directions"].get("bpf-to-native", 0),
              counts["portal_directions"].get("native-to-bpf", 0),
              counts["native_direct_relocations"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
