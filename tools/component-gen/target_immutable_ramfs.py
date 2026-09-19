#!/usr/bin/env python3
"""Pack regular files into a successor-owned immutable ramfs artifact."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import stat
import sys
import tempfile
from typing import Any, Sequence

import source_component


FORMAT_VERSION = 1
ALIGNMENT = 8
IMMUTABLE_MODES = {0o444, 0o555}


class RamfsError(ValueError):
    pass


def fail(message: str) -> None:
    raise RamfsError(message)


def canonical_ramfs_path(value: Any) -> str:
    if not isinstance(value, str) or not value.startswith("/") or value == "/":
        fail("ramfs path must be a non-root absolute POSIX path")
    if "\\" in value or "\0" in value:
        fail("ramfs path contains a forbidden character")
    parts = value.split("/")[1:]
    if any(not part or part in {".", ".."} for part in parts):
        fail(f"ramfs path is not canonical: {value!r}")
    if pathlib.PurePosixPath(value).as_posix() != value:
        fail(f"ramfs path is not canonical: {value!r}")
    return value


def canonical_source_path(value: Any) -> pathlib.PurePosixPath:
    if not isinstance(value, str) or not value or value.startswith("/"):
        fail("source path must be a non-empty relative POSIX path")
    if "\\" in value or "\0" in value:
        fail("source path contains a forbidden character")
    parts = value.split("/")
    if any(not part or part in {".", ".."} for part in parts):
        fail(f"source path is not canonical: {value!r}")
    result = pathlib.PurePosixPath(value)
    if result.as_posix() != value:
        fail(f"source path is not canonical: {value!r}")
    return result


def immutable_mode(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value not in IMMUTABLE_MODES:
        fail("ramfs mode must be 0444 or 0555")
    return value


def stable_regular_identity(metadata: os.stat_result) -> tuple[int, ...]:
    return (metadata.st_dev, metadata.st_ino, metadata.st_mode,
            metadata.st_size, metadata.st_mtime_ns, metadata.st_ctime_ns)


def read_regular(base: pathlib.Path, relative: pathlib.PurePosixPath) -> bytes:
    current = base
    parts = relative.parts
    try:
        for index, part in enumerate(parts):
            current = current / part
            metadata = current.lstat()
            if stat.S_ISLNK(metadata.st_mode):
                fail(f"ramfs source must not traverse a symlink: {relative}")
            if index != len(parts) - 1 and not stat.S_ISDIR(metadata.st_mode):
                fail(f"ramfs source parent is not a directory: {relative}")
        flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(current, flags)
    except OSError as error:
        fail(f"cannot open ramfs source {relative}: {error}")
    try:
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode):
            fail(f"ramfs source is not a regular file: {relative}")
        chunks = []
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        data = b"".join(chunks)
        final = os.fstat(descriptor)
        if (stable_regular_identity(metadata) != stable_regular_identity(final) or
                final.st_size != len(data)):
            fail(f"ramfs source changed while being read: {relative}")
        return data
    finally:
        os.close(descriptor)


def load_input(path: pathlib.Path) -> tuple[dict[str, Any], bytes]:
    data = read_regular(path.parent, pathlib.PurePosixPath(path.name))

    def no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        value: dict[str, Any] = {}
        for key, item in pairs:
            if key in value:
                fail(f"duplicate JSON key {key!r} in ramfs input descriptor")
            value[key] = item
        return value

    value = json.loads(data.decode("utf-8"), object_pairs_hook=no_duplicates)
    if not isinstance(value, dict):
        fail("ramfs input descriptor root must be an object")
    if data != source_component.canonical(value):
        fail("ramfs input descriptor is not canonical JSON")
    if set(value) != {"artifact_kind", "files", "format_version"}:
        fail("ramfs input descriptor fields differ")
    if (value["artifact_kind"] != "ebpfos-immutable-ramfs-input" or
            value["format_version"] != FORMAT_VERSION or
            not isinstance(value["files"], list) or not value["files"]):
        fail("ramfs input descriptor is invalid")
    return value, data


def generate(args: argparse.Namespace) -> dict[str, Any]:
    input_path = pathlib.Path(os.path.abspath(args.input))
    try:
        input_metadata = input_path.lstat()
    except OSError as error:
        fail(f"cannot inspect ramfs input descriptor: {error}")
    if not stat.S_ISREG(input_metadata.st_mode):
        fail("ramfs input descriptor is not a regular file")
    output = pathlib.Path(args.output).resolve()
    if not output.parent.is_dir() or output.exists():
        fail("ramfs output boundary is invalid")
    descriptor, descriptor_bytes = load_input(input_path)

    entries = []
    seen = set()
    for value in descriptor["files"]:
        if (not isinstance(value, dict) or
                set(value) not in ({"mode", "path", "source"},
                                   {"mode", "path", "link"})):
            fail("ramfs file descriptor fields differ")
        path = canonical_ramfs_path(value["path"])
        mode = immutable_mode(value["mode"])
        if path in seen:
            fail(f"duplicate ramfs path: {path}")
        seen.add(path)
        if "source" in value:
            source = canonical_source_path(value["source"])
            entries.append({
                "key": path, "mode": mode, "path": path,
                "source": source.as_posix(),
                "data": read_regular(input_path.parent, source),
            })
        else:
            entries.append({
                "key": canonical_ramfs_path(value["link"]),
                "link": canonical_ramfs_path(value["link"]),
                "mode": mode, "path": path,
            })

    by_path = {value["path"]: value for value in entries}
    for value in entries:
        if "link" not in value:
            continue
        target = by_path.get(value["key"])
        if (target is None or "link" in target or
                target["mode"] != value["mode"]):
            fail(f"ramfs link {value['path']} is not one regular ramfs file")
    entries.sort(key=lambda value: value["path"])

    directories = {"/"}
    for path in seen:
        parts = path.split("/")[1:]
        for end in range(1, len(parts)):
            ancestor = "/" + "/".join(parts[:end])
            if ancestor in seen:
                fail(f"regular ramfs path is also a directory: {ancestor}")
            directories.add(ancestor)

    stage = pathlib.Path(tempfile.mkdtemp(
        prefix=".target-immutable-ramfs-", dir=output.parent))
    try:
        image = bytearray()
        records = []
        inputs = []
        for path in sorted(directories):
            path_identity = source_component.sha256_bytes(
                b"ebpfos-immutable-ramfs-path-v1\0" + path.encode("utf-8"))
            identity = source_component.sha256_bytes(source_component.canonical({
                "artifact_kind": "ebpfos-immutable-ramfs-directory",
                "format_version": FORMAT_VERSION,
                "mode": 0o555,
                "path_identity": path_identity,
            }))
            records.append({
                "donor_resource": False,
                "id": identity,
                "immutable": True,
                "kind": "directory",
                "mode": 0o555,
                "native_fallback": 0,
                "owner": "successor-immutable-ramfs",
                "path": path,
                "path_identity": path_identity,
            })
        # One amortized extent per distinct (content, mode).  An immutable
        # ramfs may expose the same bytes under several paths, so identical
        # regular files share an extent and a newc hardlink; this also keeps
        # the image inside the successor physical reservation.
        groups: dict[tuple[str, int], dict[str, Any]] = {}
        for value in entries:
            target = by_path[value["key"]]
            key = (source_component.sha256_bytes(target["data"]),
                   target["mode"])
            group = groups.setdefault(
                key, {"content_identity": key[0], "data": target["data"],
                      "mode": key[1]})
            value["group"] = key
            group.setdefault("paths", []).append(value["path"])
        extents: dict[tuple[str, int], int] = {}
        for key in sorted(groups):
            image.extend(b"\0" * (-len(image) % ALIGNMENT))
            extents[key] = len(image)
            image.extend(groups[key]["data"])
        for value in entries:
            group = groups[value["group"]]
            path_identity = source_component.sha256_bytes(
                b"ebpfos-immutable-ramfs-path-v1\0" + value["path"].encode("utf-8"))
            content_identity = group["content_identity"]
            identity = source_component.sha256_bytes(source_component.canonical({
                "artifact_kind": "ebpfos-immutable-ramfs-regular-file",
                "content_identity": content_identity,
                "format_version": FORMAT_VERSION,
                "mode": value["mode"],
                "path_identity": path_identity,
            }))
            records.append({
                "content_identity": content_identity,
                "donor_resource": False,
                "id": identity,
                "image_offset": extents[value["group"]],
                "immutable": True,
                "kind": "regular",
                "mode": value["mode"],
                "native_fallback": 0,
                "owner": "successor-immutable-ramfs",
                "path": value["path"],
                "path_identity": path_identity,
                "size": len(group["data"]),
            })
            lineage_input = {
                "content_identity": content_identity,
                "mode": value["mode"],
                "path": value["path"],
                "path_identity": path_identity,
                "source": by_path[value["key"]]["source"],
            }
            if "link" in value:
                lineage_input["link"] = value["link"]
            inputs.append(lineage_input)
        records.sort(key=lambda value: value["path"])

        image_path = stage / "immutable-ramfs.bin"
        table_path = stage / "immutable-ramfs.ndjson"
        image_path.write_bytes(image)
        table_path.write_bytes(b"".join(
            source_component.canonical(value) for value in records))
        artifacts = {
            "immutable-ramfs.bin": {
                "bytes": image_path.stat().st_size,
                "file": image_path.name,
                "sha256": source_component.sha256_file(image_path),
            },
            "immutable-ramfs.ndjson": {
                "bytes": table_path.stat().st_size,
                "file": table_path.name,
                "records": len(records),
                "sha256": source_component.sha256_file(table_path),
            },
        }
        manifest = {
            "artifact_kind": "ebpfos-target-immutable-ramfs",
            "artifacts": artifacts,
            "boundary": {
                "directories": "explicit",
                "directory_mode": 0o555,
                "donor_resource": False,
                "immutable": True,
                "native_fallback": 0,
                "owner": "successor-immutable-ramfs",
                "path_lookup": "canonical-absolute-posix",
            },
            "counts": {
                "data_bytes": sum(len(group["data"]) for group in groups.values()),
                "directories": len(directories),
                "donor_resources": 0,
                "entries": len(records),
                "files": len(entries),
                "native_fallback": 0,
                "unknown": 0,
            },
            "files": inputs,
            "format_version": FORMAT_VERSION,
            "inputs": {
                "descriptor_sha256": source_component.sha256_bytes(
                    descriptor_bytes),
                "generator_sha256": source_component.sha256_file(
                    pathlib.Path(__file__).resolve()),
            },
            "packing": {"alignment": ALIGNMENT, "byte_order": "little"},
            "successor_ownership_complete": True,
        }
        (stage / "immutable-ramfs.manifest.json").write_bytes(
            source_component.canonical(manifest))
        stage.rename(output)
        return manifest
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    try:
        manifest = generate(parse_args(sys.argv[1:] if argv is None else argv))
    except (RamfsError, source_component.SourceComponentError, OSError,
            UnicodeError, json.JSONDecodeError) as error:
        print(f"target-immutable-ramfs: {error}", file=sys.stderr)
        return 2
    print("TARGET_IMMUTABLE_RAMFS_PASS files=%d bytes=%d "
          "donor_resource=false native_fallback=0" % (
              manifest["counts"]["files"], manifest["counts"]["data_bytes"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
