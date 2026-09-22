#!/usr/bin/env python3
"""Compile every authenticated role request with the real upstream KVM gate."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import subprocess


def digest(path: pathlib.Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def load_requests(directory: pathlib.Path) -> list[dict]:
    records = json.loads((directory / "role-requests.json").read_bytes())
    if not isinstance(records, list) or not records:
        raise SystemExit("authenticated role request index is empty")
    seen: set[str] = set()
    for record in records:
        if set(record) != {"component_identity", "role_type", "instructions",
                           "call_relocations", "request_directory"}:
            raise SystemExit("role request index has an unsupported record")
        identity = record["component_identity"]
        request_dir = pathlib.Path(record["request_directory"])
        manifest_path = request_dir / "upstream-jit-request.manifest.json"
        request_path = request_dir / "upstream-jit-request.bin"
        if identity in seen or not manifest_path.is_file() or not request_path.is_file():
            raise SystemExit("role request index is duplicate or incomplete")
        manifest = json.loads(manifest_path.read_bytes())
        if manifest.get("request_identity") != identity:
            raise SystemExit("role request identity does not match its manifest")
        seen.add(identity)
    return sorted(records, key=lambda item: (item["role_type"],
                                              item["component_identity"]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role-requests", required=True)
    parser.add_argument("--compiler-kernel", required=True)
    parser.add_argument("--compiler", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    root = pathlib.Path(__file__).resolve().parents[1]
    requests = pathlib.Path(args.role_requests)
    output = pathlib.Path(args.output)
    if output.exists():
        raise SystemExit("role artifact output already exists")
    stage = output.with_name(output.name + ".staging")
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    compiled = []
    try:
        for record in load_requests(requests):
            request_dir = pathlib.Path(record["request_directory"])
            result = stage / ("role-%016x" % record["role_type"])
            subprocess.run([
                str(root / "scripts/run-upstream-jit-compiler-kvm.sh"),
                args.compiler_kernel, args.compiler, str(request_dir), str(result),
            ], check=True)
            status = (result / "status.txt").read_text().strip()
            artifact = result / "upstream-jit-artifact.bin"
            if not status.startswith("status=completed ") or not artifact.is_file():
                raise SystemExit("upstream JIT gate did not complete truthfully")
            compiled.append({
                "component_identity": record["component_identity"],
                "role_type": record["role_type"],
                "request": str(request_dir / "upstream-jit-request.bin"),
                "request_manifest": str(request_dir / "upstream-jit-request.manifest.json"),
                "request_digest": digest(request_dir / "upstream-jit-request.bin"),
                "artifact": str(output / result.name / "upstream-jit-artifact.bin"),
                "artifact_digest": digest(artifact),
            })
        (stage / "role-artifacts.json").write_text(
            json.dumps(compiled, indent=1, sort_keys=True) + "\n")
        stage.rename(output)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    print("EBPFOS_SUCCESSOR_ROLE_ARTIFACTS roles=%d output=%s" %
          (len(compiled), output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
