#!/usr/bin/env python3
"""A role set may only be built from the image that minted its identities.

A component verifier unit records the load image its aggregate was built
from.  Binding that unit against a different image's contract or manifest
produces a role set for a closure the image never contained: today the
mismatch surfaces, if at all, as "designated role has no entry in this unit",
which is true but says nothing about why, and where identities happened to
overlap it would not surface at all.
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]


def run(script, arguments):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / script)] + arguments,
        capture_output=True, text=True)


def write_unit(directory, built_from):
    """The three files both scripts read, with a recorded source image."""
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "component-verifier-unit.bpf.bin").write_bytes(bytes(16))
    (directory / "component-verifier-unit.manifest.json").write_text(json.dumps({
        "entry_adapter_instructions": 1,
        "instructions": 2,
        "component_identities": ["sha256:" + "11" * 32],
        "component_layout": [{"component_identity": "sha256:" + "11" * 32,
                              "unit_entry_instruction": 1,
                              "packed_instructions": 1}],
        "restoration_instruction_map": [0],
    }))
    (directory / "upstream-jit-request.bin").write_bytes(bytes(32))
    (directory / "upstream-jit-request.manifest.json").write_text(json.dumps({
        "inputs": {"successor_image_manifest_sha256": built_from},
        "root": {"compiler_call_relocations": [], "component_layout": []},
    }))


class RoleImageCoherenceTest(unittest.TestCase):
    MINE = "sha256:" + "aa" * 32
    OTHER = "sha256:" + "bb" * 32

    def test_request_derivation_refuses_another_images_contract(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = pathlib.Path(raw)
            write_unit(directory / "unit", self.MINE)
            contract = directory / "contract.json"
            contract.write_text(json.dumps({"roles": [], "edges": []}))
            result = run("derive-successor-role-requests.py", [
                "--unit-directory", str(directory / "unit"),
                "--image-contract", str(contract),
                "--image-manifest-sha256", self.OTHER,
                "--output", str(directory / "out")])
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("different component identities", result.stderr)
            # Both images are named, so the mismatch is actionable.
            self.assertIn(self.MINE, result.stderr)
            self.assertIn(self.OTHER, result.stderr)
            self.assertFalse((directory / "out").exists())

    def test_binding_refuses_another_images_manifest(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = pathlib.Path(raw)
            write_unit(directory / "unit", self.OTHER)
            manifest = directory / "image.json"
            manifest.write_text(json.dumps(
                {"inputs": {"llvm_pointer_provenance_runtime_base":
                            "0xffffffff90000000"}}))
            index = directory / "index.json"
            index.write_text("[]")
            contract = directory / "contract.json"
            contract.write_text(json.dumps({"roles": [], "edges": []}))
            result = run("bind-successor-role-artifacts.py", [
                "--unit-directory", str(directory / "unit"),
                "--artifact-index", str(index),
                "--image-contract", str(contract),
                "--image-manifest", str(manifest),
                "--output", str(directory / "out")])
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(self.OTHER, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
