#!/usr/bin/env python3
"""Bind a source-component package to the minimal target runtime root."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import struct
import sys
import tempfile


class ImageError(ValueError):
    pass


def fail(message: str) -> None:
    raise ImageError(message)


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def load(path: pathlib.Path) -> dict:
    try:
        value = json.loads(path.read_bytes())
    except (OSError, json.JSONDecodeError) as error:
        fail(f"cannot read canonical JSON {path}: {error}")
    if not isinstance(value, dict) or path.read_bytes() != canonical(value):
        fail(f"non-canonical JSON object: {path}")
    return value


def stable_u64(*parts: str) -> int:
    digest = hashlib.sha256(b"\0".join(part.encode() for part in parts)).digest()
    value = int.from_bytes(digest[:8], "little")
    return value or 1


def digest_initializer(value: str) -> str:
    raw = bytes.fromhex(value.removeprefix("sha256:"))
    return ", ".join(f"0x{byte:02x}" for byte in raw)


def elf_text_sizes(path: pathlib.Path) -> tuple[int, int]:
    data = path.read_bytes()
    if (len(data) < 64 or data[:4] != b"\x7fELF" or data[4:6] != b"\x02\x01"):
        fail("runtime root object is not ELF64 little-endian")
    e_type, e_machine = struct.unpack_from("<HH", data, 16)
    shoff = struct.unpack_from("<Q", data, 40)[0]
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", data, 58)
    if (e_type != 1 or e_machine != 62 or shentsize != 64 or not shnum or
            shstrndx >= shnum or shoff + shnum * shentsize > len(data)):
        fail("runtime root object ELF identity or section table is invalid")
    string_header = struct.unpack_from("<IIQQQQIIQQ", data,
                                       shoff + shstrndx * shentsize)
    string_offset, string_size = string_header[4], string_header[5]
    if string_offset + string_size > len(data):
        fail("runtime root object string table is out of bounds")
    strings = data[string_offset:string_offset + string_size]
    text_sizes = []
    executable_size = 0
    for index in range(shnum):
        header = struct.unpack_from("<IIQQQQIIQQ", data,
                                    shoff + index * shentsize)
        name_offset = header[0]
        if name_offset >= len(strings):
            fail("runtime root object section name is out of bounds")
        end = strings.find(b"\0", name_offset)
        if end < 0:
            fail("runtime root object section name is unterminated")
        if header[2] & 4:
            executable_size += header[5]
        if strings[name_offset:end] == b".text":
            text_sizes.append(header[5])
    if len(text_sizes) != 1 or not text_sizes[0] or not executable_size:
        fail("runtime root object has no unique native .text")
    return text_sizes[0], executable_size


def build(package: pathlib.Path, runtime_object: pathlib.Path,
          output: pathlib.Path) -> dict:
    manifest_path = package / "source-component.manifest.json"
    contract_path = package / "contract.json"
    component_object = package / "source-component.bpf.o"
    for path in (manifest_path, contract_path, component_object, runtime_object):
        if not path.is_file() or path.is_symlink():
            fail(f"input must be a regular non-symlink file: {path}")
    manifest = load(manifest_path)
    contract = load(contract_path)
    artifacts = manifest.get("artifacts")
    if (manifest.get("artifact_kind") != "ebpfos-source-component-package" or
            not isinstance(artifacts, dict) or
            artifacts.get("source-component.bpf.o", {}).get("sha256") != sha256(component_object) or
            artifacts.get("contract.json", {}).get("sha256") != sha256(contract_path)):
        fail("source component package identity mismatch")
    dispatch = contract.get("dispatch")
    call = dispatch.get("component_call") if isinstance(dispatch, dict) else None
    if (contract.get("implementation") != "canonical-bpf" or
            not isinstance(call, dict) or
            call.get("publication") != "executor-root-generated-binding-required" or
            not isinstance(call.get("section"), str) or not call["section"].startswith("syscall/") or
            not isinstance(call.get("interface_sha256"), str)):
        fail("component does not expose a generated syscall call interface")
    text_size, executable_size = elf_text_sizes(runtime_object)
    component_id = manifest.get("component_id")
    if not isinstance(component_id, str) or not component_id:
        fail("component identity is absent")
    slot_id = stable_u64("ebpfos-target-runtime-slot-v1", component_id,
                         call["interface_sha256"])
    component_sha = sha256(component_object)
    runtime_sha = sha256(runtime_object)
    record = {
        "artifact_kind": "ebpfos-target-runtime-image",
        "format_version": 1,
        "component": {
            "id": component_id,
            "implementation": "canonical-bpf",
            "object": "source-component.bpf.o",
            "object_sha256": component_sha,
            "call_section": call["section"],
            "interface_sha256": call["interface_sha256"],
        },
        "root_table": {
            "format": "immutable-rcu-slot-bundle-v1",
            "slots": [{"slot_id": f"0x{slot_id:016x}",
                       "component": component_id,
                       "image_identity": "loader-asserted-sha256+kernel-checked-bpf-tag"}],
            "publication": "expected-epoch-rcu-pointer-swap",
        },
        "native_nucleus": {
            "objects": ["kernel/ebpfos/runtime_root.o"],
            "object_sha256": runtime_sha,
            "text_bytes": text_size,
            "executable_bytes": executable_size,
        },
        "boundary": {
            "donor_handoff": "not-performed",
            "image_digest_attestation": "loader-asserted-not-kernel-attested",
            "roles_closed": 0,
            "native_fallback": 0,
        },
    }
    stage = pathlib.Path(tempfile.mkdtemp(prefix=".target-runtime-", dir=output.parent))
    try:
        shutil.copyfile(component_object, stage / "source-component.bpf.o")
        (stage / "runtime-root.json").write_bytes(canonical(record))
        header = "\n".join((
            "/* Deterministically generated by target_runtime_image.py. */",
            "#ifndef EBPFOS_TARGET_RUNTIME_GENERATED_H",
            "#define EBPFOS_TARGET_RUNTIME_GENERATED_H",
            f'#define EBPFOS_TARGET_RUNTIME_COMPONENT_ID "{component_id}"',
            f'#define EBPFOS_TARGET_RUNTIME_CALL_SECTION "{call["section"]}"',
            f"#define EBPFOS_TARGET_RUNTIME_SLOT_ID 0x{slot_id:016x}ULL",
            f'#define EBPFOS_TARGET_RUNTIME_IMAGE_SHA256 "{component_sha}"',
            f'#define EBPFOS_TARGET_RUNTIME_INTERFACE_SHA256 "{call["interface_sha256"]}"',
            f'#define EBPFOS_TARGET_RUNTIME_NUCLEUS_OBJECT_SHA256 "{runtime_sha}"',
            f"#define EBPFOS_TARGET_RUNTIME_NUCLEUS_TEXT_BYTES {text_size}U",
            f"#define EBPFOS_TARGET_RUNTIME_NUCLEUS_BYTES {executable_size}U",
            "#define EBPFOS_TARGET_RUNTIME_NUCLEUS_OBJECTS 1U",
            "static const unsigned char ebpfos_target_runtime_image_digest[32] = {",
            f"    {digest_initializer(component_sha)}",
            "};",
            "#endif",
            "",
        ))
        (stage / "target-runtime.generated.h").write_text(header, encoding="ascii")
        if output.exists():
            fail(f"output already exists: {output}")
        stage.rename(output)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return record


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", required=True)
    parser.add_argument("--runtime-object", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    try:
        record = build(pathlib.Path(args.package).resolve(),
                       pathlib.Path(args.runtime_object).resolve(),
                       pathlib.Path(args.output).resolve())
    except ImageError as error:
        print(f"target-runtime-image: {error}", file=sys.stderr)
        return 2
    print("EBPFOS_TARGET_RUNTIME_IMAGE_PASS slots=%d canonical_bpf=1 "
          "native_nucleus_objects=1 native_nucleus_bytes=%d "
          "image_digest_binding=loader-asserted" %
          (len(record["root_table"]["slots"]),
           record["native_nucleus"]["executable_bytes"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
