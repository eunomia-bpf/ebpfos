#!/usr/bin/env python3
"""Fail-closed source-package bindings used by the executor-root generator."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import tempfile


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def update_contract(package: pathlib.Path, contract: dict[str, object]) -> None:
    wire = canonical(contract)
    (package / "contract.json").write_bytes(wire)
    manifest_path = package / "source-component.manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    manifest["artifacts"]["contract.json"] = {
        "bytes": len(wire),
        "sha256": "sha256:" + hashlib.sha256(wire).hexdigest(),
    }
    manifest_path.write_bytes(canonical(manifest))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--package", required=True)
    parser.add_argument("--vmlinux", required=True)
    args = parser.parse_args()
    root = pathlib.Path(args.root).resolve()
    package = pathlib.Path(args.package).resolve()
    vmlinux = pathlib.Path(args.vmlinux).resolve()
    import sys
    sys.path.insert(0, str(root / "tools/component-gen"))
    import executor_root_gen

    binding = executor_root_gen.source_component_package(package, vmlinux)
    assert len(binding["call"]["methods"]) == 2
    assert all(0 < item["method_id"] <= 0xffffffff
               for item in binding["call"]["methods"])

    def rejected(mutant: pathlib.Path, expected: str,
                 image: pathlib.Path = vmlinux) -> None:
        try:
            executor_root_gen.source_component_package(mutant, image)
        except executor_root_gen.RootError as error:
            assert expected in str(error), error
        else:
            raise AssertionError(f"source binding mutant passed: {expected}")

    with tempfile.TemporaryDirectory(prefix="ebpfos-source-binding-") as directory:
        temporary = pathlib.Path(directory)
        wrong_vmlinux = temporary / "vmlinux"
        wrong_vmlinux.write_bytes(vmlinux.read_bytes() + b"identity-drift")
        rejected(package, "package/vmlinux identity mismatch", wrong_vmlinux)

        wide = temporary / "wide-method"
        shutil.copytree(package, wide)
        contract = json.loads((wide / "contract.json").read_bytes())
        contract["dispatch"]["component_call"]["methods"][0]["method_id"] = 1 << 40
        update_contract(wide, contract)
        rejected(wide, "canonical portal methods")

        fallback = temporary / "native-fallback"
        shutil.copytree(package, fallback)
        manifest_path = fallback / "source-component.manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest["coverage"]["native_fallback"] = 1
        manifest_path.write_bytes(canonical(manifest))
        rejected(fallback, "closed mapless provider")

        extra = temporary / "extra-path"
        shutil.copytree(package, extra)
        (extra / "unclassified").mkdir()
        rejected(extra, "file closure mismatch")

    print("EXECUTOR_SOURCE_BINDING_PASS exact_vmlinux=BOUND method_u32=BOUND "
          "mixed_vmlinux=REJECTED wide_method=REJECTED "
          "native_fallback=REJECTED extra_path=REJECTED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
