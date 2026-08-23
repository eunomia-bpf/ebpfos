#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Validate one frozen external-signing request and emit a signing plan."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
from typing import Any


COMPILER_POLICY_SHA256 = (
    "sha256:0f964748093403ba524d85df100032ec503036804930994a161b7acfd150ec26"
)
KERNEL_ABI_SHA256 = (
    "sha256:30fc0136de419c62cf4a21257c2188d382af4b02a1506865889a8089803df83b"
)
MAX_SIGNATURE_BYTES = 16384
STATE_ADAPTER_CONTENT_DOMAIN = b"eBPFOS-state-adapter-content-v1\0"
STATE_ADAPTER_SIGNING_DOMAIN = b"eBPFOS-state-adapter-v1\0"
SAFE_NAME = re.compile(r"[A-Za-z0-9._/-]+\Z")
SHA256 = re.compile(r"sha256:[0-9a-f]{64}\Z")

PROFILES: dict[str, dict[str, Any]] = {
    "production": {
        "realm_id": "11df03bf203375e4d74418d780c9764b",
        "root_bundle_id": "file-provider-production-root-v1",
        "signer_class": "production",
        "test_only": False,
        "runtime_policy_sha256": (
            "sha256:b4721fb33796ca60ff946729ab8f1fa224c5b1137071402f21343df3be8fa8a4"
        ),
        "requests": {
            "policy-g1": (
                "policy-record",
                "policies/g1.signing-payload.bin",
                "signatures/policy-g1.p7s",
            ),
            "production-v1": (
                "component-descriptor",
                "descriptors/production-v1.signing-payload.bin",
                "signatures/production-v1.p7s",
            ),
            "production-v2": (
                "component-descriptor",
                "descriptors/production-v2.signing-payload.bin",
                "signatures/production-v2.p7s",
            ),
        },
    },
    "fault-test": {
        "realm_id": "44306f2b7acc4442b4ea2e690c9e18d5",
        "root_bundle_id": "file-provider-fault-test-root-v1",
        "signer_class": "fault-test",
        "test_only": True,
        "runtime_policy_sha256": (
            "sha256:8ad3dd1373afd1aa6cae19713e66b80c5bd77c1f65c5cd5f9c13b12016ab5df9"
        ),
        "requests": {
            "policy-g1": (
                "policy-record",
                "policies/g1.signing-payload.bin",
                "signatures/policy-g1.p7s",
            ),
            "policy-g2": (
                "policy-record",
                "policies/g2.signing-payload.bin",
                "signatures/policy-g2.p7s",
            ),
            "recovery-e2": (
                "component-descriptor",
                "descriptors/recovery-e2.signing-payload.bin",
                "signatures/recovery-e2.p7s",
            ),
            "recovery-e3-fault": (
                "component-descriptor",
                "descriptors/recovery-e3-fault.signing-payload.bin",
                "signatures/recovery-e3-fault.p7s",
            ),
            "recovery-e4": (
                "component-descriptor",
                "descriptors/recovery-e4.signing-payload.bin",
                "signatures/recovery-e4.p7s",
            ),
            "split-reader": (
                "component-descriptor",
                "descriptors/split-reader.signing-payload.bin",
                "signatures/split-reader.p7s",
            ),
            "split-writer": (
                "component-descriptor",
                "descriptors/split-writer.signing-payload.bin",
                "signatures/split-writer.p7s",
            ),
            "split-v2-reader": (
                "component-descriptor",
                "descriptors/split-v2-reader.signing-payload.bin",
                "signatures/split-v2-reader.p7s",
            ),
            "split-v2-writer": (
                "component-descriptor",
                "descriptors/split-v2-writer.signing-payload.bin",
                "signatures/split-v2-writer.p7s",
            ),
            "split-v1-to-v2": (
                "state-adapter",
                "adapters/split-v1-to-v2.signing-payload.bin",
                "signatures/split-v1-to-v2.p7s",
            ),
        },
    },
}


class AdmissionError(Exception):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AdmissionError(message)


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_bytes())
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AdmissionError(f"cannot parse {path.name}: {exc}") from exc
    require(isinstance(value, dict), f"{path.name} must contain a JSON object")
    return value


def safe_relative(name: Any) -> PurePosixPath:
    require(isinstance(name, str) and bool(name), "file name must be a nonempty string")
    require(SAFE_NAME.fullmatch(name) is not None, f"unsafe package path: {name!r}")
    relative = PurePosixPath(name)
    require(not relative.is_absolute(), f"absolute package path: {name}")
    require(
        all(part not in ("", ".", "..") for part in relative.parts),
        f"non-canonical package path: {name}",
    )
    require(relative.as_posix() == name, f"non-canonical package path: {name}")
    return relative


def existing_regular(package: Path, name: Any) -> Path:
    relative = safe_relative(name)
    candidate = package.joinpath(*relative.parts)
    try:
        mode = candidate.lstat().st_mode
    except OSError as exc:
        raise AdmissionError(f"missing package file: {relative}") from exc
    require(stat.S_ISREG(mode), f"package file is not regular: {relative}")
    expected = package.joinpath(*relative.parts)
    try:
        require(
            candidate.resolve(strict=True) == expected,
            f"package file crosses a symlink: {relative}",
        )
    except OSError as exc:
        raise AdmissionError(f"cannot resolve package file: {relative}") from exc
    return candidate


def absent_regular_output(package: Path, name: Any) -> PurePosixPath:
    relative = safe_relative(name)
    candidate = package.joinpath(*relative.parts)
    require(not candidate.exists() and not candidate.is_symlink(), f"signature already exists: {relative}")
    current = package
    for part in relative.parts[:-1]:
        current = current / part
        if current.exists() or current.is_symlink():
            require(current.is_dir() and not current.is_symlink(), f"unsafe output parent: {relative}")
    return relative


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(block)
    except OSError as exc:
        raise AdmissionError(f"cannot hash {path.name}: {exc}") from exc
    return "sha256:" + digest.hexdigest()


def package_inventory(package: Path) -> set[str]:
    result: set[str] = set()
    for current_name, directory_names, file_names in os.walk(package, followlinks=False):
        current = Path(current_name)
        for name in directory_names:
            path = current / name
            relative = path.relative_to(package).as_posix()
            require(stat.S_ISDIR(path.lstat().st_mode), f"package directory is linked or special: {relative}")
            safe_relative(relative)
        for name in file_names:
            path = current / name
            relative = path.relative_to(package).as_posix()
            require(stat.S_ISREG(path.lstat().st_mode), f"package file is linked or special: {relative}")
            safe_relative(relative)
            result.add(relative)
    return result


def validate_file_record(package: Path, record: Any) -> tuple[str, Path]:
    require(isinstance(record, dict), "file record must be an object")
    name = record.get("file")
    expected_hash = record.get("sha256")
    expected_size = record.get("size")
    require(isinstance(expected_hash, str) and SHA256.fullmatch(expected_hash), f"bad hash for {name}")
    require(isinstance(expected_size, int) and expected_size >= 0, f"bad size for {name}")
    path = existing_regular(package, name)
    require(path.stat().st_size == expected_size, f"size mismatch for {name}")
    require(sha256(path) == expected_hash, f"SHA256 mismatch for {name}")
    return str(name), path


def validate(profile: str, package_arg: str) -> list[tuple[str, str, str, int]]:
    expected = PROFILES[profile]
    package_input = Path(package_arg)
    require(not package_input.is_symlink(), "package directory must not be a symlink")
    try:
        package = package_input.resolve(strict=True)
    except OSError as exc:
        raise AdmissionError(f"cannot resolve package directory: {exc}") from exc
    require(package.is_dir(), "package path is not a directory")

    request_path = existing_regular(package, "signing-request.json")
    manifest_path = existing_regular(package, "package.manifest.json")
    load_check_path = existing_regular(package, "package.load-check.json")
    request = load_json(request_path)
    manifest = load_json(manifest_path)
    load_check = load_json(load_check_path)

    require(request.get("artifact_kind") == "external-signing-request", "wrong signing-request kind")
    require(request.get("format_version") == 1, "wrong signing-request version")
    require(request.get("private_key_operations_permitted") is False, "package requests private-key operations")
    require(request.get("profile") == profile, "signing-request profile mismatch")
    require(request.get("realm_id") == expected["realm_id"], "signing-request realm mismatch")

    require(manifest.get("artifact_kind") == "kernel-admission-package-foundation", "wrong package kind")
    require(manifest.get("format_version") == 1, "wrong package version")
    require(manifest.get("profile") == profile, "package profile mismatch")
    require(manifest.get("realm_id") == expected["realm_id"], "package realm mismatch")
    require(manifest.get("root_bundle_id") == expected["root_bundle_id"], "package root mismatch")
    require(manifest.get("signer_class") == expected["signer_class"], "package signer class mismatch")
    require(manifest.get("test_only") is expected["test_only"], "package test-only marker mismatch")
    require(manifest.get("host_compiler_admission_complete") is True, "host compiler admission incomplete")
    require(manifest.get("package_admissible") is False, "unexpected pre-admitted package")
    require(manifest.get("signing_complete") is False, "unexpected signing-complete package")
    require(manifest.get("runtime_enrollment_complete") is False, "unexpected runtime-enrolled package")

    require(load_check.get("artifact_kind") == "kernel-admission-load-check", "wrong load-check kind")
    require(load_check.get("format_version") == 1, "wrong load-check version")
    require(load_check.get("profile") == profile, "load-check profile mismatch")
    require(load_check.get("realm_id") == expected["realm_id"], "load-check realm mismatch")
    require(load_check.get("test_only") is expected["test_only"], "load-check test-only marker mismatch")
    require(load_check.get("package_admissible") is False, "unexpected pre-admitted load check")
    require(load_check.get("signing_complete") is False, "unexpected signing-complete load check")
    require(load_check.get("runtime_enrollment_complete") is False, "unexpected runtime-enrolled load check")
    separation = load_check.get("production_test_separation")
    require(isinstance(separation, dict), "missing load-check separation record")
    require(separation.get("cross_realm_artifacts_permitted") is False, "load check permits cross-realm artifacts")
    require(separation.get("profile") == profile, "load-check separation profile mismatch")
    require(separation.get("root_bundle_id") == expected["root_bundle_id"], "load-check separation root mismatch")
    require(separation.get("signer_class") == expected["signer_class"], "load-check separation signer mismatch")
    manifest_record_name, _ = validate_file_record(package, load_check.get("package_manifest"))
    require(manifest_record_name == "package.manifest.json", "wrong load-check manifest path")

    anchors = manifest.get("trust_anchors")
    require(isinstance(anchors, dict), "missing package trust anchors")
    compiler = anchors.get("compiler_policy")
    runtime = anchors.get("runtime_policy")
    require(isinstance(compiler, dict), "missing compiler-policy anchor")
    require(isinstance(runtime, dict), "missing runtime-policy anchor")
    require(compiler.get("sha256") == COMPILER_POLICY_SHA256, "compiler-policy pin mismatch")
    require(runtime.get("sha256") == expected["runtime_policy_sha256"], "runtime-policy pin mismatch")
    require(anchors.get("kernel_abi_sha256") == KERNEL_ABI_SHA256, "kernel-ABI pin mismatch")

    signatures = manifest.get("signatures")
    require(isinstance(signatures, dict), "missing manifest signing section")
    require(signatures.get("status") == "required-external", "wrong signing status")
    requests = request.get("requests")
    require(isinstance(requests, list), "signing requests must be an array")
    require(signatures.get("requests") == requests, "manifest/request signing inventory mismatch")
    request_record = signatures.get("request_manifest")
    require(isinstance(request_record, dict), "missing signing-request record")
    require(request_record.get("file") == "signing-request.json", "wrong signing-request path")
    validate_file_record(package, request_record)

    trusted_files = manifest.get("trusted_files")
    require(isinstance(trusted_files, list) and trusted_files, "empty trusted-file inventory")
    trusted_names: set[str] = set()
    for record in trusted_files:
        name, _ = validate_file_record(package, record)
        require(name not in trusted_names, f"duplicate trusted file: {name}")
        trusted_names.add(name)
    actual_files = package_inventory(package)
    expected_files = trusted_names | {
        "package.load-check.json",
        "package.manifest.json",
        "signing-request.json",
    }
    require(actual_files == expected_files, "package file inventory differs from the frozen manifest")

    expected_requests = expected["requests"]
    require(len(requests) == len(expected_requests), "wrong signing-request count")
    seen_ids: set[str] = set()
    seen_payloads: set[str] = set()
    seen_signatures: set[str] = set()
    plan: list[tuple[str, str, str, int]] = []
    for item in requests:
        require(isinstance(item, dict), "signing request must be an object")
        request_id = item.get("id")
        require(isinstance(request_id, str) and request_id in expected_requests, f"unexpected request id: {request_id}")
        require(request_id not in seen_ids, f"duplicate request id: {request_id}")
        seen_ids.add(request_id)
        expected_kind, expected_payload, expected_signature = expected_requests[request_id]
        require(item.get("kind") == expected_kind, f"kind mismatch for {request_id}")
        require(item.get("root_bundle_id") == expected["root_bundle_id"], f"root mismatch for {request_id}")
        require(item.get("signer_class") == expected["signer_class"], f"signer mismatch for {request_id}")
        require(item.get("signature_format") == "pkcs7-detached-der", f"format mismatch for {request_id}")
        require(item.get("max_signature_bytes") == MAX_SIGNATURE_BYTES, f"signature limit mismatch for {request_id}")
        payload_name, payload_path = validate_file_record(package, item.get("payload"))
        require(payload_name == expected_payload, f"payload path mismatch for {request_id}")
        require(payload_name in trusted_names, f"untrusted signing payload for {request_id}")
        if expected_kind == "state-adapter":
            record_name, record_path = validate_file_record(package, item.get("record"))
            require(
                record_name == "adapters/split-v1-to-v2.record.bin",
                "state-adapter record path mismatch",
            )
            require(record_name in trusted_names, "untrusted state-adapter record")
            record_bytes = record_path.read_bytes()
            require(
                len(record_bytes) == 640 and record_bytes[:8] == b"EBPFADP1",
                "state-adapter fixed record mismatch",
            )
            expected_content = "sha256:" + hashlib.sha256(
                STATE_ADAPTER_CONTENT_DOMAIN + record_bytes
            ).hexdigest()
            require(
                item.get("content_digest") == expected_content,
                "state-adapter content digest mismatch",
            )
            require(
                payload_path.read_bytes() == STATE_ADAPTER_SIGNING_DOMAIN + record_bytes,
                "state-adapter signing domain or record binding mismatch",
            )
        signature_name = absent_regular_output(package, item.get("detached_signature_file")).as_posix()
        require(signature_name == expected_signature, f"signature path mismatch for {request_id}")
        require(payload_name not in seen_payloads, f"duplicate signing payload: {payload_name}")
        require(signature_name not in seen_signatures, f"duplicate signature output: {signature_name}")
        seen_payloads.add(payload_name)
        seen_signatures.add(signature_name)
        plan.append((request_id, payload_name, signature_name, MAX_SIGNATURE_BYTES))
    require(seen_ids == set(expected_requests), "incomplete signing-request inventory")
    return sorted(plan)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=sorted(PROFILES))
    parser.add_argument("package")
    args = parser.parse_args()
    try:
        plan = validate(args.profile, args.package)
    except AdmissionError as exc:
        print(f"admission-request-plan: {exc}", file=sys.stderr)
        return 2
    for request_id, payload, signature, maximum in plan:
        sys.stdout.write(f"{request_id}\t{payload}\t{signature}\t{maximum}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
