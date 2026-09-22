#!/usr/bin/env python3
"""Focused checks for authenticated role-request indexing and rollback."""

import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/build-successor-role-artifacts.py"
spec = importlib.util.spec_from_file_location("role_artifact_bridge", SCRIPT)
bridge = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(bridge)


def request_tree(root: pathlib.Path, identity: str) -> pathlib.Path:
    role = root / "role-0000000000000001"
    role.mkdir(parents=True)
    (role / "upstream-jit-request.bin").write_bytes(b"request")
    (role / "upstream-jit-request.manifest.json").write_text(
        json.dumps({"request_identity": identity}))
    (root / "role-requests.json").write_text(json.dumps([{
        "component_identity": identity,
        "role_type": 1,
        "instructions": 1,
        "call_relocations": 0,
        "request_directory": str(role),
    }]))
    return root


with tempfile.TemporaryDirectory() as raw:
    temporary = pathlib.Path(raw)
    identity = "sha256:" + "12" * 32
    requests = request_tree(temporary / "requests", identity)
    assert bridge.load_requests(requests)[0]["component_identity"] == identity

    manifest = requests / "role-0000000000000001/upstream-jit-request.manifest.json"
    manifest.write_text(json.dumps({"request_identity": "sha256:" + "34" * 32}))
    try:
        bridge.load_requests(requests)
    except SystemExit as error:
        assert "identity" in str(error)
    else:
        raise AssertionError("mismatched request identity was accepted")

    manifest.write_text(json.dumps({"request_identity": identity}))
    output = temporary / "published"
    completed = subprocess.run([
        sys.executable, str(SCRIPT), "--role-requests", str(requests),
        "--compiler-kernel", str(temporary / "missing-kernel"),
        "--compiler", "/bin/false", "--output", str(output),
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    assert completed.returncode != 0
    assert not output.exists()
    assert not output.with_name(output.name + ".staging").exists()

print("SUCCESSOR_ROLE_ARTIFACT_BRIDGE_PASS identity=exact rollback=atomic")
