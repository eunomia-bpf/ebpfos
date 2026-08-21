#!/usr/bin/env python3
"""Offline fail-closed tests for the fixed Step-3 package consumer."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from typing import Any


PRODUCTION = (
    "production",
    "11df03bf203375e4d74418d780c9764b",
    "file-provider-production-root-v1",
)
FAULT_TEST = (
    "fault-test",
    "44306f2b7acc4442b4ea2e690c9e18d5",
    "file-provider-fault-test-root-v1",
)
KERNEL_ABI = "sha256:30fc0136de419c62cf4a21257c2188d382af4b02a1506865889a8089803df83b"


def run(loader: pathlib.Path, package: pathlib.Path, identity: tuple[str, str, str],
        command: str = "verify-foundation") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(loader), command, str(package), *identity, KERNEL_ABI],
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def require_success(result: subprocess.CompletedProcess[str], context: str) -> None:
    if result.returncode:
        raise AssertionError(f"{context}: expected success\n{result.stderr}")


def require_failure(result: subprocess.CompletedProcess[str], context: str) -> None:
    if not result.returncode:
        raise AssertionError(f"{context}: expected fail-closed rejection\n{result.stdout}")


def hardlink_copy(source: pathlib.Path, target: pathlib.Path) -> None:
    shutil.copytree(source, target, copy_function=os.link)


def rewrite_manifest(package: pathlib.Path, value: dict[str, Any]) -> None:
    path = package / "package.manifest.json"
    path.unlink()
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def manifest_mutant(source: pathlib.Path, parent: pathlib.Path, name: str,
                    mutate: Callable[[dict[str, Any]], None]) -> pathlib.Path:
    target = parent / name
    hardlink_copy(source, target)
    value = json.loads((source / "package.manifest.json").read_text(encoding="utf-8"))
    mutate(value)
    rewrite_manifest(target, value)
    return target


def raw_manifest_mutant(source: pathlib.Path, parent: pathlib.Path, name: str,
                        mutate: Callable[[str], str]) -> pathlib.Path:
    target = parent / name
    hardlink_copy(source, target)
    path = target / "package.manifest.json"
    text = (source / "package.manifest.json").read_text(encoding="utf-8")
    path.unlink()
    path.write_text(mutate(text), encoding="utf-8")
    return target


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--loader", type=pathlib.Path, required=True)
    parser.add_argument("--production", type=pathlib.Path, required=True)
    parser.add_argument("--fault-test", type=pathlib.Path, required=True)
    args = parser.parse_args()

    require_success(run(args.loader, args.production, PRODUCTION), "production package")
    require_success(run(args.loader, args.fault_test, FAULT_TEST), "fault-test package")
    require_failure(run(args.loader, args.production, FAULT_TEST), "production/fault mix")
    require_failure(
        run(args.loader, args.production, (PRODUCTION[0], "0" * 32, PRODUCTION[2])),
        "wrong realm",
    )
    require_failure(
        run(args.loader, args.production, (PRODUCTION[0], PRODUCTION[1], "wrong-root")),
        "wrong root",
    )
    wrong_abi = subprocess.run(
        [str(args.loader), "verify-foundation", str(args.production), *PRODUCTION,
         "sha256:" + "0" * 64],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    require_failure(wrong_abi, "wrong kernel ABI pin")
    require_failure(run(args.loader, args.production, PRODUCTION, "verify-staged"),
                    "missing detached signatures")

    with tempfile.TemporaryDirectory(prefix="ebpfos-loader-mutants.") as temporary:
        parent = pathlib.Path(temporary)
        boolean_mutants = {
            "host-incomplete": ("host_compiler_admission_complete", False),
            "self-signed-status": ("signing_complete", True),
            "self-admissible-status": ("package_admissible", True),
            "self-enrolled-status": ("runtime_enrollment_complete", True),
        }
        for name, (field, replacement) in boolean_mutants.items():
            target = manifest_mutant(
                args.production, parent, name,
                lambda value, f=field, r=replacement: value.__setitem__(f, r),
            )
            require_failure(run(args.loader, target, PRODUCTION), name)

        target = manifest_mutant(
            args.production, parent, "unknown-top-level",
            lambda value: value.__setitem__("untrusted_extension", True),
        )
        require_failure(run(args.loader, target, PRODUCTION), "unknown top-level field")

        target = raw_manifest_mutant(
            args.production,
            parent,
            "duplicate-key",
            lambda text: '{"format_version":1,' + text[1:],
        )
        require_failure(run(args.loader, target, PRODUCTION), "duplicate JSON key")

        target = raw_manifest_mutant(
            args.production, parent, "malformed-json",
            lambda text: text.replace('"format_version":1', '"format_version" 1', 1),
        )
        require_failure(run(args.loader, target, PRODUCTION), "malformed JSON")

        def flip_hash(value: dict[str, Any]) -> None:
            value["trusted_files"][0]["sha256"] = "sha256:" + "0" * 64

        target = manifest_mutant(args.production, parent, "wrong-hash", flip_hash)
        require_failure(run(args.loader, target, PRODUCTION), "trusted hash")

        target = manifest_mutant(
            args.production, parent, "wrong-size",
            lambda value: value["trusted_files"][0].__setitem__(
                "size", value["trusted_files"][0]["size"] + 1
            ),
        )
        require_failure(run(args.loader, target, PRODUCTION), "trusted size")

        target = manifest_mutant(
            args.production, parent, "unsafe-path",
            lambda value: value["trusted_files"][0].__setitem__("file", "../escape"),
        )
        require_failure(run(args.loader, target, PRODUCTION), "path traversal")

        def duplicate_trusted(value: dict[str, Any]) -> None:
            value["trusted_files"].insert(1, dict(value["trusted_files"][0]))

        target = manifest_mutant(args.production, parent, "duplicate-trusted", duplicate_trusted)
        require_failure(run(args.loader, target, PRODUCTION), "duplicate trusted path")

        target = manifest_mutant(
            args.production, parent, "cross-profile-use",
            lambda value: value["descriptors"][0].__setitem__("use_id", 4),
        )
        require_failure(run(args.loader, target, PRODUCTION), "cross-profile use")

        def direct_fallback(value: dict[str, Any]) -> None:
            old = value["artifacts"][0]["object"]["file"]
            new = ".build/bpf-native/file_v1.bpf.o"
            value["artifacts"][0]["object"]["file"] = new
            value["descriptors"][0]["object"]["file"] = new
            next(item for item in value["trusted_files"] if item["file"] == old)["file"] = new

        target = manifest_mutant(args.production, parent, "direct-object-fallback", direct_fallback)
        require_failure(run(args.loader, target, PRODUCTION), "direct object fallback")

        target = manifest_mutant(
            args.production, parent, "signature-path",
            lambda value: value["signatures"]["requests"][0].__setitem__(
                "detached_signature_file", "signatures/other.p7s"
            ),
        )
        require_failure(run(args.loader, target, PRODUCTION), "signature path drift")

        content = parent / "content-mutant"
        hardlink_copy(args.production, content)
        record = content / "policies/g1.record.bin"
        data = bytearray(record.read_bytes())
        data[-1] ^= 1
        record.unlink()
        record.write_bytes(data)
        require_failure(run(args.loader, content, PRODUCTION), "trusted content mutation")

        intermediate = parent / "symlink-intermediate"
        hardlink_copy(args.production, intermediate)
        shutil.rmtree(intermediate / "metadata")
        (intermediate / "metadata").symlink_to(args.production / "metadata", target_is_directory=True)
        require_failure(run(args.loader, intermediate, PRODUCTION), "intermediate symlink")

        staged = parent / "bounded-signatures"
        hardlink_copy(args.production, staged)
        requests = json.loads((staged / "signing-request.json").read_text(encoding="utf-8"))
        pkcs7_shape = bytes.fromhex("300d06092a864886f70d010702a000")
        for request in requests["requests"]:
            signature = staged / request["detached_signature_file"]
            signature.parent.mkdir(parents=True, exist_ok=True)
            signature.write_bytes(pkcs7_shape)
        require_success(run(args.loader, staged, PRODUCTION, "verify-staged"),
                        "bounded DER staging")
        first_signature = staged / requests["requests"][0]["detached_signature_file"]
        first_signature.write_bytes(pkcs7_shape + b"\x00")
        require_failure(run(args.loader, staged, PRODUCTION, "verify-staged"),
                        "DER trailing bytes")

        package_link = parent / "package-link"
        package_link.symlink_to(args.production, target_is_directory=True)
        require_failure(run(args.loader, package_link, PRODUCTION), "package symlink")

    print("admission-loader offline mutants: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
