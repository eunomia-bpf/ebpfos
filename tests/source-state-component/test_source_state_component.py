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
            "integer state is not uniquely defined")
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


def mutable_real(package: pathlib.Path) -> None:
    manifest = json.loads((package / "source-state.manifest.json").read_text())
    contract = json.loads((package / "contract.json").read_text())
    schema = manifest["state_schema"]
    assert manifest["format_version"] == 3
    assert manifest["profile"] == "mutable-discovered-v1"
    assert manifest["component_id"] == "linux.lib.sys-info.mutable-state"
    assert manifest["inputs"]["source"] == "lib/sys_info.c"
    assert manifest["inputs"]["inventory_entity"]["aliases"] == ["kernel_si_mask"]
    assert schema["global"] == "kernel_si_mask"
    assert schema["type"] == {"element_bits": 64, "elements": 1,
                              "kind": "integer-scalar", "signed": False}
    assert schema["bytes"] == schema["alignment"] == 8
    assert schema["mutability"] == "mutable"
    assert schema["schema_version"] == 1
    assert schema["map"]["flags"] == ["frozen-before-load", "mutable-program",
                                       "exclusive-program-owner"]
    assert schema["migration"] == {
        "abstraction": "byte-exact-typed-array-v1",
        "authority_rule": "target-subset-source-or-explicit-grant",
        "compatibility": ["type", "size", "alignment", "version"],
        "precommit_failure": "source-unchanged-target-burned",
        "publication": "single-component-graph-epoch",
        "rollback": "source-remains-reachable",
    }
    schema_without_hash = {key: value for key, value in schema.items()
                           if key != "schema_sha256"}
    assert schema["schema_sha256"] == "sha256:" + hashlib.sha256(
        canonical(schema_without_hash).encode()).hexdigest()
    assert contract["capabilities"] == ["state.read", "state.write"]
    assert contract["effects"] == ["map.lookup", "state.read", "state.write"]
    assert [item["operation"] for item in contract["exports"]] == ["read", "write"]
    assert [item["operation"] for item in manifest["interface"]["methods"]] == [
        "read", "write"]
    assert manifest["import"]["capabilities"] == ["state.read"]
    assert manifest["boundary"]["mutable_state"] == "typed-arena-lowered"
    assert manifest["boundary"]["hot_replacement_claim"] is False
    assert (package / "state-arena.bin").read_bytes() == bytes(8)


def synthetic_mutable(root: pathlib.Path, tool: pathlib.Path, clang: pathlib.Path,
                      bpftool: pathlib.Path) -> None:
    with tempfile.TemporaryDirectory(prefix="ebpfos-source-mutable-negative-") as directory:
        base = pathlib.Path(directory)
        kernel, kernel_out = base / "kernel", base / "kernel-out"
        kernel.mkdir(); kernel_out.mkdir()
        source = kernel / "state.c"
        source_text = "unsigned long arena_state = 0;\n"
        source.write_text(source_text, encoding="ascii")
        saved = kernel_out / ".state.o.cmd"
        saved.write_text(
            f"savedcmd_state.o := gcc -nostdinc -D__KERNEL__ -std=gnu11 -O2 -m64 "
            f"-c -o state.o {source}\n\nsource_state.o := {source}\n", encoding="ascii")
        vmlinux = kernel_out / "vmlinux"
        vmlinux.write_bytes(b"synthetic mutable vmlinux\n")
        vmlinux_sha = "sha256:" + hashlib.sha256(vmlinux.read_bytes()).hexdigest()
        state_sha = "sha256:" + hashlib.sha256(bytes(8)).hexdigest()
        entity_id = "sha256:" + "4" * 64
        inventory, symbols = base / "entities.ndjson", base / "symbols.ndjson"
        entity = {"address": 8192, "aliases": ["arena_state"],
                  "classification": {"binding_sha256": "sha256:" + "5" * 64,
                    "classification_source": "exact-x86-elf-inventory",
                    "kind": "source-recompile-required", "lowering": "source-llvm-first",
                    "proof_status": "source-component-binding-required"},
                  "id": entity_id, "section": ".bss", "sha256": state_sha,
                  "size": 8, "source_sha256": vmlinux_sha}
        symbol = {"entity_id": entity_id, "name": "arena_state",
                  "source_sha256": vmlinux_sha, "type": 1}
        manifest = base / "whole-image.manifest.json"
        manifest_value = {"artifact_kind": "ebpfos-whole-image-inventory",
                          "format_version": 3, "artifacts": {},
                          "inputs": [{"id": "vmlinux", "sha256": vmlinux_sha}]}

        def write_inventory(value: dict[str, object]) -> None:
            inventory.write_text(canonical(value), encoding="ascii")
            symbols.write_text(canonical(symbol), encoding="ascii")
            manifest_value["artifacts"] = {
                path.name: {"bytes": path.stat().st_size, "file": path.name,
                            "records": 1, "sha256": "sha256:" + hashlib.sha256(
                                path.read_bytes()).hexdigest()}
                for path in (inventory, symbols)
            }
            manifest.write_text(canonical(manifest_value), encoding="ascii")

        write_inventory(entity)
        spec = base / "spec.json"
        spec_value = {
            "artifact_kind": "ebpfos-source-state-component-input",
            "component_id": "test.source.mutable", "format_version": 2,
            "runtime_vectors": [{"expected": 0, "index": 0, "operation": "read"},
                                {"expected": 9, "index": 0,
                                 "operation": "write-read", "value": 9}],
            "state_export": {"authority_ceiling": ["state.read", "state.write"],
                "schema_version": 1, "selection": {"alignment": 8,
                    "element_bits": 64, "elements": 1, "mutability": "mutable",
                    "shape": "integer-scalar-or-array"}},
            "translation_unit": {"command": ".state.o.cmd", "source": "state.c"},
        }
        spec.write_text(canonical(spec_value), encoding="ascii")
        package = base / "package"
        run(command(tool, "generate", root, kernel, kernel_out, spec, inventory,
                    package, clang, bpftool))
        run(command(tool, "verify", root, kernel, kernel_out, spec, inventory,
                    package, clang, bpftool))

        source.write_text("unsigned int arena_state = 0;\n", encoding="ascii")
        run(command(tool, "generate", root, kernel, kernel_out, spec, inventory,
                    base / "type-drift", clang, bpftool),
            "integer state is not uniquely defined")
        source.write_text(source_text + "unsigned long second_state = 0;\n",
                          encoding="ascii")
        run(command(tool, "generate", root, kernel, kernel_out, spec, inventory,
                    base / "ambiguous", clang, bpftool),
            "integer state is not uniquely defined")
        source.write_text("unsigned long arena_state = 1;\n", encoding="ascii")
        run(command(tool, "generate", root, kernel, kernel_out, spec, inventory,
                    base / "initializer-drift", clang, bpftool),
            "runtime vector differs from LLVM initializer")
        source.write_text(source_text, encoding="ascii")

        write_inventory({**entity, "size": 4})
        run(command(tool, "generate", root, kernel, kernel_out, spec, inventory,
                    base / "size-drift", clang, bpftool), "state size differs")
        write_inventory({**entity, "aliases": ["arena_state", "alias_state"]})
        run(command(tool, "generate", root, kernel, kernel_out, spec, inventory,
                    base / "alias", clang, bpftool), "unmodelled alias")
        write_inventory(entity)

        for field, changed, expected in (
            ("authority_ceiling", ["state.read"], "authority/schema profile"),
            ("schema_version", 2, "authority/schema profile"),
        ):
            mutant = json.loads(json.dumps(spec_value))
            mutant["state_export"][field] = changed
            spec.write_text(canonical(mutant), encoding="ascii")
            run(command(tool, "generate", root, kernel, kernel_out, spec, inventory,
                        base / (field + "-drift"), clang, bpftool), expected)
        spec.write_text(canonical(spec_value), encoding="ascii")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--tool", required=True)
    parser.add_argument("--package", required=True)
    parser.add_argument("--mutable-package", required=True)
    parser.add_argument("--kernel-out", required=True)
    parser.add_argument("--inventory", required=True)
    parser.add_argument("--clang", required=True)
    parser.add_argument("--bpftool", required=True)
    args = parser.parse_args()
    root = pathlib.Path(args.root).resolve()
    tool = pathlib.Path(args.tool).resolve()
    package = pathlib.Path(args.package).resolve()
    mutable_package = pathlib.Path(args.mutable_package).resolve()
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
    mutable_real(mutable_package)
    synthetic_mutable(root, tool, pathlib.Path(args.clang), pathlib.Path(args.bpftool))
    print("SOURCE_STATE_COMPONENT_FOCUSED_PASS real_tu=kernel/lib/bitrev.c "
          "global=byte_rev_table bytes=256 source_ir=BOUND whole_image_entity=BOUND "
          "canonical_bpf=1 frozen_readonly_arena=1 exact_vectors=4 mutable=REJECTED "
          "state_drift=REJECTED input_mutants=3 reproducibility=BYTE_EXACT "
          "native_fallback=0 whole_tu_claim=NOT_MADE hot_replacement_claim=NOT_MADE")
    print("SOURCE_MUTABLE_STATE_COMPONENT_FOCUSED_PASS real_tu=kernel/lib/sys_info.c "
          "selection=LLVM_TYPED_AUTO global=kernel_si_mask type=u64 size=8 alignment=8 "
          "mutability=mutable schema_version=1 methods=read,write migration=OBLIGATION_BOUND "
          "type_drift=REJECTED size_drift=REJECTED alias=REJECTED "
          "authority_drift=REJECTED schema_drift=REJECTED ambiguity=REJECTED "
          "native_fallback=0 hot_replacement_claim=NOT_MADE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
