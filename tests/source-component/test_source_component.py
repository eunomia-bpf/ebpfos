#!/usr/bin/env python3
"""Persistent fail-closed tests for the generic kernel-TU source compiler."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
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


def negative(root: pathlib.Path, tool: pathlib.Path, fixture: pathlib.Path,
             inventory: pathlib.Path, effects: pathlib.Path, donor: pathlib.Path,
             clang: pathlib.Path, llvm_link: pathlib.Path, bpftool: pathlib.Path,
             expected: str, *, bind_after_reject: bool = False,
             symlink_source: bool = False) -> str:
    with tempfile.TemporaryDirectory(prefix="ebpfos-source-negative-") as directory:
        temporary = pathlib.Path(directory)
        kernel = temporary / "kernel"
        kernel_out = temporary / "kernel-out"
        kernel.mkdir()
        kernel_out.mkdir()
        source = kernel / "fixture.c"
        if symlink_source:
            target = temporary / "fixture-target.c"
            shutil.copyfile(fixture, target)
            source.symlink_to(target)
        else:
            shutil.copyfile(fixture, source)
        (kernel_out / ".config").write_text("CONFIG_X86_64=y\n", encoding="ascii")
        command = kernel_out / ".fixture.o.cmd"
        command.write_text(
            f"savedcmd_fixture.o := gcc -nostdinc -D__KERNEL__ -std=gnu11 "
            f"-O2 -m64 -c -o fixture.o {source}\n\n"
            f"source_fixture.o := {source}\n",
            encoding="ascii",
        )
        spec = {
            "artifact_kind": "ebpfos-source-component-input",
            "component_id": "test.fixture",
            "format_version": 1,
            "imports": [],
            "koperation_bindings": [],
            "runtime_vectors": [{"args": [1], "expected": 1,
                                 "export": "source_fixture"}],
            "translation_unit": {"command": ".fixture.o.cmd", "source": "fixture.c"},
        }
        spec_path = temporary / "spec.json"
        spec_path.write_text(canonical(spec), encoding="ascii")
        command_line = [
            "python3", str(tool), "generate", "--root", str(root),
            "--kernel", str(kernel), "--kernel-out", str(kernel_out),
            "--spec", str(spec_path), "--inventory", str(inventory),
            "--effect-registry", str(effects), "--donor-manifest", str(donor),
            "--output", str(temporary / "output"), "--clang", str(clang),
            "--llvm-link", str(llvm_link), "--bpftool", str(bpftool),
        ]
        output = run(command_line, expected)
        if bind_after_reject:
            match = re.search(r"sha256:[0-9a-f]{64}", output)
            assert match, output
            spec["koperation_bindings"] = [{
                "obligation_sha256": match.group(0),
                "descriptor": "test.bound-but-not-lowered",
                "effects": ["test.effect"],
                "capabilities": ["test.capability"],
            }]
            spec_path.write_text(canonical(spec), encoding="ascii")
            run(command_line,
                "KOperation obligation is bound but canonical source lowering is not yet available")
        return output


def synthetic_mutations(tool: pathlib.Path, clang: pathlib.Path,
                        llvm_link: pathlib.Path, bpftool: pathlib.Path,
                        effects_source: pathlib.Path, donor_source: pathlib.Path) -> None:
    with tempfile.TemporaryDirectory(prefix="ebpfos-source-inputs-") as directory:
        root = pathlib.Path(directory)
        kernel = root / "kernel"
        kernel_out = root / "kernel-out"
        kernel.mkdir()
        kernel_out.mkdir()
        source = kernel / "fixture.c"
        source.write_text("unsigned int source_fixture(unsigned int v) { return v + 1; }\n",
                          encoding="ascii")
        command = kernel_out / ".fixture.o.cmd"
        command.write_text(
            f"savedcmd_fixture.o := gcc -nostdinc -D__KERNEL__ -std=gnu11 "
            f"-O2 -m64 -c -o fixture.o {source}\n\n"
            f"source_fixture.o := {source}\n", encoding="ascii")
        (kernel_out / ".config").write_text("CONFIG_X86_64=y\n", encoding="ascii")
        vmlinux = kernel_out / "vmlinux"
        vmlinux.write_bytes(b"exact synthetic vmlinux identity\n")
        vmlinux_sha = "sha256:" + hashlib.sha256(vmlinux.read_bytes()).hexdigest()
        inventory = root / "entities.ndjson"
        inventory_manifest = root / "whole-image.manifest.json"

        def write_inventory(source_sha: str, entity_sha: str = "sha256:" + "2" * 64) -> None:
            inventory.write_text(canonical({
                "address": 4096, "aliases": ["source_fixture"],
                "classification": {
                    "kind": "source-recompile-required",
                    "lowering": "source-llvm-first",
                    "proof_status": "source-component-binding-required",
                    "classification_source": "exact-x86-elf-inventory",
                    "binding_sha256": "sha256:" + "4" * 64,
                },
                "id": "sha256:" + "1" * 64, "sha256": entity_sha,
                "size": 16, "source_sha256": source_sha,
            }), encoding="ascii")
            data = inventory.read_bytes()
            inventory_manifest.write_text(canonical({
                "artifact_kind": "ebpfos-whole-image-inventory", "format_version": 3,
                "artifacts": {"entities.ndjson": {
                    "bytes": len(data), "file": "entities.ndjson", "records": 1,
                    "sha256": "sha256:" + hashlib.sha256(data).hexdigest(),
                }},
                "inputs": [{"id": "vmlinux", "sha256": vmlinux_sha}],
            }), encoding="ascii")

        write_inventory("sha256:" + "3" * 64)
        effects = root / "effects.json"
        donor = root / "donor.json"
        shutil.copyfile(effects_source, effects)
        shutil.copyfile(donor_source, donor)
        spec = root / "spec.json"
        spec_value = {
            "artifact_kind": "ebpfos-source-component-input",
            "component_id": "test.reproducible",
            "format_version": 1, "imports": [], "koperation_bindings": [],
            "runtime_vectors": [{"args": [7], "expected": 8,
                                 "export": "source_fixture"}],
            "translation_unit": {"command": ".fixture.o.cmd", "source": "fixture.c"},
        }
        spec.write_text(canonical(spec_value), encoding="ascii")
        package = root / "package"
        base = ["--root", str(root), "--kernel", str(kernel),
                "--kernel-out", str(kernel_out), "--spec", str(spec),
                "--inventory", str(inventory), "--effect-registry", str(effects),
                "--donor-manifest", str(donor), "--clang", str(clang),
                "--llvm-link", str(llvm_link), "--bpftool", str(bpftool)]
        run(["python3", str(tool), "generate", *base,
             "--output", str(root / "identity-mismatch")],
            "whole-image entity/vmlinux identity mismatch")
        write_inventory(vmlinux_sha)
        run(["python3", str(tool), "generate", *base, "--output", str(package)])
        run(["python3", str(tool), "verify", *base, "--output", str(package)])

        originals = {path: path.read_bytes() for path in
                     (source, command, inventory, inventory_manifest, effects, donor, spec)}
        mutations = {
            source: originals[source] + b"\n",
            command: originals[command] + b"\n",
            effects: canonical({
                **json.loads(originals[effects]),
                "koperation_import_patterns": json.loads(originals[effects])[
                    "koperation_import_patterns"] + [{
                        "pattern": "test_effect", "effect": "test.effect",
                        "capability": "test.capability",
                    }],
            }).encode("ascii"),
            donor: canonical({
                **json.loads(originals[donor]),
                "adaptations": [{**json.loads(originals[donor])["adaptations"][0],
                                 "summary": "coherent-mutant"}] +
                               json.loads(originals[donor])["adaptations"][1:],
            }).encode("ascii"),
            spec: canonical({**spec_value,
                             "runtime_vectors": [{"args": [7], "expected": 9,
                                                  "export": "source_fixture"}]}).encode("ascii"),
        }
        changed_inventory = canonical({
            **json.loads(originals[inventory]), "sha256": "sha256:" + "4" * 64,
        }).encode("ascii")
        mutations[inventory] = changed_inventory
        for path, changed in mutations.items():
            path.write_bytes(changed)
            if path == inventory:
                manifest_value = json.loads(originals[inventory_manifest])
                manifest_value["artifacts"]["entities.ndjson"]["bytes"] = len(changed)
                manifest_value["artifacts"]["entities.ndjson"]["sha256"] = \
                    "sha256:" + hashlib.sha256(changed).hexdigest()
                inventory_manifest.write_text(canonical(manifest_value), encoding="ascii")
            run(["python3", str(tool), "verify", *base, "--output", str(package)],
                "source component")
            path.write_bytes(originals[path])
            inventory_manifest.write_bytes(originals[inventory_manifest])

        second = root / "second-package"
        run(["python3", str(tool), "generate", *base, "--output", str(second)])
        assert {item.name for item in package.iterdir()} == {
            item.name for item in second.iterdir()
        }
        assert all((package / item.name).read_bytes() == item.read_bytes()
                   for item in second.iterdir())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--tool", required=True)
    parser.add_argument("--package", required=True)
    parser.add_argument("--kernel-out", required=True)
    parser.add_argument("--inventory", required=True)
    parser.add_argument("--effect-registry", required=True)
    parser.add_argument("--donor-manifest", required=True)
    parser.add_argument("--clang", required=True)
    parser.add_argument("--llvm-link", required=True)
    parser.add_argument("--bpftool", required=True)
    args = parser.parse_args()
    root = pathlib.Path(args.root).resolve()
    package = pathlib.Path(args.package).resolve()
    tool = pathlib.Path(args.tool).resolve()
    inventory = pathlib.Path(args.inventory).resolve()
    effects = pathlib.Path(args.effect_registry).resolve()
    donor = pathlib.Path(args.donor_manifest).resolve()
    clang = pathlib.Path(args.clang).resolve()
    llvm_link = pathlib.Path(args.llvm_link).resolve()
    bpftool = pathlib.Path(args.bpftool).resolve()

    manifest = json.loads((package / "source-component.manifest.json").read_text())
    contract = json.loads((package / "contract.json").read_text())
    assert manifest["component_id"] == "linux.lib.bcd"
    assert manifest["counts"] == {
        "calls": 0, "exports": 2, "functions": 2, "globals": 0,
        "imports": 0, "koperation_obligations": 0, "relocations": 0,
        "unknown": 0,
    }
    assert manifest["coverage"] == {
        "classification_complete": True, "hot_replacement_claim": False,
        "inline_asm": "koperation-binding-required", "native_fallback": 0,
        "ordinary_c": "canonical-bpf", "roles_closed": 0,
        "runtime_vectors": "test-oracle-data-not-component-semantics",
        "unknown": 0, "whole_kernel_claim": False,
        "xdp": "verifier-adapter-not-os-dispatch",
    }
    assert contract["implementation"] == "canonical-bpf"
    assert contract["imports"] == [] and contract["state_schema"] == []
    assert contract["effects"] == ["compute.pure"]
    assert len({item["dispatch_slot"] for item in contract["exports"]}) == 2
    call = contract["dispatch"]["component_call"]
    assert call["abi"] == "ebpfos-component-call-frame-v1"
    assert call["context_size"] == 304
    assert call["section"] == "syscall/ebpfos_source_component_call"
    assert call["subprogram_strategy"] == "optimizer-inline-or-fail-closed"
    assert call["publication"] == "executor-root-generated-binding-required"
    assert call["methods"] == sorted(call["methods"], key=lambda item: item["method_id"])
    assert all(0 < item["method_id"] <= 0xffffffff for item in call["methods"])
    assert {item["method_id"] for item in call["methods"]} == {
        item["dispatch_slot"] for item in contract["exports"]
    }
    assert all(item["input_bytes"] == 8 and item["output_bytes"] == 8
               for item in call["methods"])
    assert all(item["call_frame"]["method_id"] == item["dispatch_slot"]
               for item in contract["exports"])
    interface = {key: call[key] for key in (
        "abi", "context_size", "argument_encoding", "result_encoding", "methods"
    )}
    assert call["interface_sha256"] == "sha256:" + hashlib.sha256(
        canonical(interface).encode("ascii")
    ).hexdigest()
    assert all(item["native_classification"] == "canonical-bpf"
               and item["native_proof_status"] == "verifier-admission-required"
               for item in manifest["whole_image_reconciliation"].values())
    classifications = [json.loads(line) for line in
                       (package / "classifications.ndjson").read_text().splitlines()]
    assert {(item["kind"], item["classification"]) for item in classifications} == {
        ("function", "canonical-bpf")
    }
    assert all(set(("source_sha256", "ir_sha256", "object_sha256")) <= set(item)
               for item in classifications)

    fixtures = root / "tests/source-component/fixtures"
    negative(root, tool, fixtures / "unresolved.c", inventory, effects, donor,
             clang, llvm_link, bpftool, "unresolved generated import")
    negative(root, tool, fixtures / "inline-asm.c", inventory, effects, donor,
             clang, llvm_link, bpftool, "unbound KOperation obligation",
             bind_after_reject=True)
    negative(root, tool, fixtures / "unsupported-effect.c", inventory, effects, donor,
             clang, llvm_link, bpftool, "unbound KOperation obligation")
    negative(root, tool, fixtures / "unmatched-effect.c", inventory, effects, donor,
             clang, llvm_link, bpftool, "unresolved generated import")
    negative(root, tool, fixtures / "global.c", inventory, effects, donor,
             clang, llvm_link, bpftool, "global/state requires typed arena")
    negative(root, tool, fixtures / "pointer.c", inventory, effects, donor,
             clang, llvm_link, bpftool, "unsupported non-scalar LLVM type")
    negative(root, tool, fixtures / "recursive.c", inventory, effects, donor,
             clang, llvm_link, bpftool,
             "source export carries an incompatible LLVM noinline")
    negative(root, tool, fixtures / "unresolved.c", inventory, effects, donor,
             clang, llvm_link, bpftool, "regular non-symlink", symlink_source=True)

    with tempfile.TemporaryDirectory(prefix="ebpfos-source-path-") as directory:
        invalid = pathlib.Path(directory) / "invalid.json"
        value = json.loads((root / "contracts/source-first/linux-lib-bcd.json").read_text())
        value["translation_unit"]["source"] = "../escape.c"
        invalid.write_text(canonical(value), encoding="ascii")
        run(["python3", str(tool), "generate", "--root", str(root),
             "--kernel", str(root / "kernel"), "--kernel-out", args.kernel_out,
             "--spec", str(invalid), "--inventory", str(inventory),
             "--effect-registry", str(effects), "--donor-manifest", str(donor),
             "--output", str(pathlib.Path(directory) / "output"),
             "--clang", str(clang), "--llvm-link", str(llvm_link),
             "--bpftool", str(bpftool)], "must not escape its declared root")

    synthetic_mutations(tool, clang, llvm_link, bpftool, effects, donor)

    with tempfile.TemporaryDirectory(prefix="ebpfos-source-mutant-") as directory:
        mutant = pathlib.Path(directory) / "package"
        shutil.copytree(package, mutant)
        records = (mutant / "classifications.ndjson").read_text().splitlines()
        value = json.loads(records[0])
        value["classification"] = "unknown"
        records[0] = canonical(value).rstrip("\n")
        (mutant / "classifications.ndjson").write_text("\n".join(records) + "\n")
        output = run([
            "python3", str(tool), "verify", "--root", str(root),
            "--kernel", str(root / "kernel"), "--kernel-out", args.kernel_out,
            "--spec", str(root / "contracts/source-first/linux-lib-bcd.json"),
            "--inventory", str(inventory), "--effect-registry", str(effects),
            "--donor-manifest", str(donor), "--output", str(mutant),
            "--clang", str(clang), "--llvm-link", str(llvm_link),
            "--bpftool", str(bpftool),
        ], "artifact mismatch: classifications.ndjson")
        assert "artifact mismatch" in output

    print("SOURCE_COMPONENT_FOCUSED_PASS real_tu=kernel/lib/bcd.c functions=2 "
          "exports=2 imports=0 relocations=0 unknown=0 unresolved=REJECTED "
          "inline_asm=KOPERATION_REQUIRED unsupported_effect=KOPERATION_REQUIRED "
          "unmatched_effect=REJECTED global=REJECTED pointer=REJECTED "
          "recursive_subprogram=REJECTED typed_provider=GENERATED_MAPLESS "
          "bound_unlowered=REJECTED path_escape=REJECTED symlink=REJECTED "
          "input_mutants=6 inventory_vmlinux_mismatch=REJECTED reproducibility=BYTE_EXACT "
          "classification_mutant=REJECTED native_fallback=0 whole_kernel_claim=NOT_MADE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
