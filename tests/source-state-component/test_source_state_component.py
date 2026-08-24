#!/usr/bin/env python3
"""Persistent exact-input and fail-closed tests for source typed arenas."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n"


def run(command: list[str], expected: str | None = None) -> str:
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    output = result.stdout + result.stderr
    if expected is None:
        assert result.returncode == 0, output
    else:
        assert result.returncode != 0, output
        assert expected in output, output
    return output


def command(tool: pathlib.Path, mode: str, root: pathlib.Path,
            kernel: pathlib.Path, kernel_out: pathlib.Path, spec: pathlib.Path,
            inventory: pathlib.Path, output: pathlib.Path, clang: pathlib.Path,
            bpftool: pathlib.Path) -> list[str]:
    return ["python3", str(tool), mode, "--root", str(root), "--kernel", str(kernel),
            "--kernel-out", str(kernel_out), "--spec", str(spec),
            "--inventory", str(inventory), "--output", str(output),
            "--clang", str(clang), "--bpftool", str(bpftool)]


def synthetic(root: pathlib.Path, tool: pathlib.Path, clang: pathlib.Path,
              bpftool: pathlib.Path) -> None:
    with tempfile.TemporaryDirectory(prefix="ebpfos-source-state-negative-") as directory:
        base = pathlib.Path(directory)
        kernel = base / "kernel"
        kernel_out = base / "kernel-out"
        kernel.mkdir()
        kernel_out.mkdir()
        source = kernel / "state.c"
        source.write_text("const unsigned char state_table[4] = {1, 2, 3, 4};\n",
                          encoding="ascii")
        saved = kernel_out / ".state.o.cmd"
        saved.write_text(
            f"savedcmd_state.o := gcc -nostdinc -D__KERNEL__ -std=gnu11 -O2 -m64 "
            f"-c -o state.o {source}\n\nsource_state.o := {source}\n", encoding="ascii")
        vmlinux = kernel_out / "vmlinux"
        vmlinux.write_bytes(b"synthetic exact vmlinux\n")
        vmlinux_sha = "sha256:" + hashlib.sha256(vmlinux.read_bytes()).hexdigest()
        state_bytes = bytes((1, 2, 3, 4))
        state_sha = "sha256:" + hashlib.sha256(state_bytes).hexdigest()
        entity_id = "sha256:" + "1" * 64
        inventory = base / "entities.ndjson"
        entity = {
            "address": 4096, "aliases": ["state_table"],
            "classification": {"binding_sha256": "sha256:" + "2" * 64,
                "classification_source": "exact-x86-elf-inventory",
                "kind": "source-recompile-required", "lowering": "source-llvm-first",
                "proof_status": "source-component-binding-required"},
            "id": entity_id, "sha256": state_sha, "size": 4,
            "source_sha256": vmlinux_sha,
        }
        inventory.write_text(canonical(entity), encoding="ascii")
        symbols = base / "symbols.ndjson"
        symbols.write_text(canonical({
            "entity_id": entity_id, "name": "state_table", "source_sha256": vmlinux_sha,
            "type": 1,
        }), encoding="ascii")
        manifest = base / "whole-image.manifest.json"
        manifest_value = {
            "artifact_kind": "ebpfos-whole-image-inventory", "format_version": 3,
            "artifacts": {
                "entities.ndjson": {"bytes": inventory.stat().st_size,
                    "file": "entities.ndjson", "records": 1,
                    "sha256": "sha256:" + hashlib.sha256(inventory.read_bytes()).hexdigest()},
                "symbols.ndjson": {"bytes": symbols.stat().st_size,
                    "file": "symbols.ndjson", "records": 1,
                    "sha256": "sha256:" + hashlib.sha256(symbols.read_bytes()).hexdigest()},
            },
            "inputs": [{"id": "vmlinux", "sha256": vmlinux_sha}],
        }
        manifest.write_text(canonical(manifest_value), encoding="ascii")
        spec = base / "spec.json"
        spec_value = {
            "artifact_kind": "ebpfos-source-state-component-input",
            "component_id": "test.source.state", "format_version": 1,
            "runtime_vectors": [{"expected": 1, "index": 0},
                                {"expected": 4, "index": 3}],
            "state_export": {"global": "state_table"},
            "translation_unit": {"command": ".state.o.cmd", "source": "state.c"},
        }
        spec.write_text(canonical(spec_value), encoding="ascii")
        package = base / "package"
        run(command(tool, "generate", root, kernel, kernel_out, spec, inventory,
                    package, clang, bpftool))
        run(command(tool, "verify", root, kernel, kernel_out, spec, inventory,
                    package, clang, bpftool))
        second = base / "second"
        run(command(tool, "generate", root, kernel, kernel_out, spec, inventory,
                    second, clang, bpftool))
        assert {item.name for item in package.iterdir()} == {
            item.name for item in second.iterdir()}
        assert all(item.read_bytes() == (second / item.name).read_bytes()
                   for item in package.iterdir())

        originals = {path: path.read_bytes() for path in
                     (source, saved, vmlinux, inventory, symbols, manifest, spec)}
        mutations = [
            (source, originals[source] + b"\n", "source state"),
            (saved, originals[saved] + b"\n", "source state"),
            (spec, canonical({**spec_value, "runtime_vectors": [
                {"expected": 2, "index": 0}]}).encode(), "runtime vector differs"),
        ]
        for path, changed, expected in mutations:
            path.write_bytes(changed)
            run(command(tool, "verify", root, kernel, kernel_out, spec, inventory,
                        package, clang, bpftool), expected)
            path.write_bytes(originals[path])

        bad_source = originals[source].replace(b"const ", b"")
        source.write_bytes(bad_source)
        run(command(tool, "generate", root, kernel, kernel_out, spec, inventory,
                    base / "mutable", clang, bpftool),
            "scalar-array state is not uniquely defined")
        source.write_bytes(originals[source])

        changed_entity = {**entity, "sha256": "sha256:" + "3" * 64}
        inventory.write_text(canonical(changed_entity), encoding="ascii")
        manifest_value["artifacts"]["entities.ndjson"].update({
            "bytes": inventory.stat().st_size,
            "sha256": "sha256:" + hashlib.sha256(inventory.read_bytes()).hexdigest(),
        })
        manifest.write_text(canonical(manifest_value), encoding="ascii")
        run(command(tool, "generate", root, kernel, kernel_out, spec, inventory,
                    base / "state-drift", clang, bpftool),
            "LLVM state bytes differ from exact whole-image entity")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--tool", required=True)
    parser.add_argument("--package", required=True)
    parser.add_argument("--kernel-out", required=True)
    parser.add_argument("--inventory", required=True)
    parser.add_argument("--clang", required=True)
    parser.add_argument("--bpftool", required=True)
    args = parser.parse_args()
    root = pathlib.Path(args.root).resolve()
    tool = pathlib.Path(args.tool).resolve()
    package = pathlib.Path(args.package).resolve()
    manifest = json.loads((package / "source-state.manifest.json").read_text())
    contract = json.loads((package / "contract.json").read_text())
    assert manifest["component_id"] == "linux.lib.bitrev.state"
    assert manifest["counts"] == {"canonical_bpf_programs": 2,
                                   "generated_imports": 1, "selected_globals": 1,
                                   "state_arenas": 1, "unknown": 0}
    assert manifest["state_schema"]["element_bits"] == 8
    assert manifest["state_schema"]["elements"] == 256
    assert manifest["state_schema"]["initializer_sha256"] == \
        "sha256:459cb7f92764cf14cedc73ac8441f9632c2f3c921d6548a7f0672d182b2f13f6"
    assert (package / "state-arena.bin").read_bytes()[:16] == bytes.fromhex(
        "008040c020a060e0109050d030b070f0")
    assert contract["implementation"] == "canonical-bpf"
    assert contract["state_schema"] == [manifest["state_schema"]]
    assert contract["capabilities"] == ["state.read"]
    caller = json.loads((package / "caller.contract.json").read_text())
    assert caller["imports"] == [manifest["import"]]
    assert caller["dispatch"]["component_call"] == manifest["caller"]["interface"] | {
        "program": "ebpfos_source_graph_caller",
        "section": "syscall/ebpfos_source_graph_caller",
    }
    assert manifest["role_type"] == manifest["import"]["role_type"]
    assert manifest["caller"]["program"]["relocations"] == [
        "bpf_ebpfos_executor_root_call", "ebpfos_executor_import_manifest"]
    assert manifest["boundary"]["x86_instruction_lifter"] == "audit-only-not-used"
    assert manifest["boundary"]["hot_replacement_claim"] is False
    sys.path.insert(0, str(root / "tools/component-gen"))
    import whole_image
    vmlinux_sha = whole_image.sha256_file(pathlib.Path(args.kernel_out) / "vmlinux")
    bindings, inputs = whole_image.source_component_bindings(
        [str(package)], vmlinux_sha
    )
    entity_id = manifest["inputs"]["inventory_entity"]["entity_id"]
    assert set(bindings) == {entity_id}
    assert bindings[entity_id]["entity_kind"] == "state"
    assert bindings[entity_id]["classification_source"] == "source-state-package-v2"
    native = manifest["inputs"]["inventory_entity"]
    entity = {"id": entity_id, "image": "vmlinux", "kind": "state",
              "address": native["address"], "size": native["size"],
              "sha256": native["entity_sha256"]}
    whole_image.apply_source_binding(entity, bindings[entity_id])
    assert entity["classification"]["kind"] == "canonical-bpf"
    assert entity["classification"]["lowering"] == \
        "source-llvm-typed-readonly-arena-v1"
    assert entity["classification"]["classification_source"] == \
        "source-state-package-v2"
    assert inputs == [{"component_id": manifest["component_id"],
                       "entity_ids": [entity_id],
                       "manifest_sha256": whole_image.sha256_file(
                           package / "source-state.manifest.json")}]

    with tempfile.TemporaryDirectory(prefix="ebpfos-source-state-mutant-") as directory:
        mutant = pathlib.Path(directory) / "package"
        shutil.copytree(package, mutant)
        arena = bytearray((mutant / "state-arena.bin").read_bytes())
        arena[0] ^= 1
        (mutant / "state-arena.bin").write_bytes(arena)
        run(command(tool, "verify", root, root / "kernel",
                    pathlib.Path(args.kernel_out),
                    root / "contracts/source-first/linux-lib-bitrev-state.json",
                    pathlib.Path(args.inventory), mutant,
                    pathlib.Path(args.clang), pathlib.Path(args.bpftool)),
            "recorded artifact mismatch: state-arena.bin")
    synthetic(root, tool, pathlib.Path(args.clang), pathlib.Path(args.bpftool))
    print("SOURCE_STATE_COMPONENT_FOCUSED_PASS real_tu=kernel/lib/bitrev.c "
          "global=byte_rev_table bytes=256 source_ir=BOUND whole_image_entity=BOUND "
          "canonical_bpf=1 frozen_readonly_arena=1 exact_vectors=4 mutable=REJECTED "
          "state_drift=REJECTED input_mutants=3 reproducibility=BYTE_EXACT "
          "native_fallback=0 whole_tu_claim=NOT_MADE hot_replacement_claim=NOT_MADE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
