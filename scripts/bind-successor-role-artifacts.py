#!/usr/bin/env python3
"""Bind an authenticated role-artifact index into one atomic program set."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
import upstream_jit_binding as binding  # noqa: E402


def sha(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-index", required=True)
    parser.add_argument("--image-contract", required=True)
    parser.add_argument("--unit-program", required=True)
    parser.add_argument("--unit-subprograms", required=True)
    parser.add_argument("--unit-layout", required=True)
    parser.add_argument("--image-manifest", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    records = json.loads(pathlib.Path(args.artifact_index).read_bytes())
    artifacts, manifests = {}, {}
    for record in records:
        identity = record["component_identity"]
        artifact = pathlib.Path(record["artifact"])
        request = pathlib.Path(record["request"])
        manifest = pathlib.Path(record["request_manifest"])
        if identity in artifacts or not artifact.is_file() or not request.is_file() or not manifest.is_file():
            binding.fail("role artifact index is duplicate or incomplete")
        if record["artifact_digest"] != "sha256:" + sha(artifact) or \
                record["request_digest"] != "sha256:" + sha(request):
            binding.fail("role artifact index digest does not match its bytes")
        described = json.loads(manifest.read_bytes())
        if described.get("request_identity") != identity:
            binding.fail("role artifact identity does not match its request")
        artifacts[identity] = str(artifact)
        manifests[identity] = described
    published = binding.emit_role_program_set_atomically(
        json.loads(pathlib.Path(args.image_contract).read_bytes()),
        pathlib.Path(args.unit_program).read_bytes(),
        json.loads(pathlib.Path(args.unit_subprograms).read_bytes()),
        json.loads(pathlib.Path(args.unit_layout).read_bytes()),
        artifacts, manifests, "sha256:" + sha(pathlib.Path(args.image_manifest)),
        args.output,
        verifier_source_sha256=sha(ROOT / "kernel/kernel/bpf/verifier.c"),
        jit_source_sha256=sha(ROOT / "kernel/arch/x86/net/bpf_jit_comp.c"))
    print("EBPFOS_SUCCESSOR_ROLE_SET_BOUND members=%d output=%s" %
          (len(published["members"]), args.output))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except binding.BindingError as error:
        print("EBPFOS_SUCCESSOR_ROLE_SET_BIND_FAIL %s" % error, file=sys.stderr)
        raise SystemExit(2)
