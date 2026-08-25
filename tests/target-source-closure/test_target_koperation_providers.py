#!/usr/bin/env python3
"""Compile exact inline and intrinsic KOperation provider ABIs to x86_64."""

from __future__ import annotations

import pathlib
import subprocess
import sys
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))

import source_component  # noqa: E402
import target_koperation_closure as KOPERATIONS  # noqa: E402


def symbol(identity: str) -> str:
    return "__ebpfos_koperation_" + identity.removeprefix("sha256:")


def main() -> int:
    profile = "dynamic:i64:dynamic:i64"
    inline_identity = source_component.stable_id(
        "tinyconfig-koperation-leaf-v1", "sideeffect", "movq $1, $0",
        "=r,r", "i64(i64)", profile)
    register_identity = source_component.stable_id(
        "tinyconfig-koperation-register-v1", "read", "rsp", "i64")
    context_identity = source_component.stable_id(
        "tinyconfig-koperation-context-v1", "returnaddress", "ptr(i32)")
    records = {
        "unit": {
            "lowered_inline_asm": [{
                "abi": "direct", "argument_profile": [profile],
                "arguments": [{"llvm_prefix": "i64", "type": "i64",
                               "value": "dynamic", "value_kind": "dynamic"}],
                "constraints": "=r,r",
                "constraints_sha256": source_component.sha256_bytes(b"=r,r"),
                "descriptor_identity": inline_identity, "line": 1,
                "qualifiers": "sideeffect", "signature": "i64(i64)",
                "symbol": symbol(inline_identity), "template": "movq $1, $0",
                "template_sha256": source_component.sha256_bytes(b"movq $1, $0"),
            }],
            "named_register_koperations": [{
                "abi": "direct", "descriptor_identity": register_identity,
                "line": 2, "operation": "read", "register": "rsp",
                "symbol": symbol(register_identity), "value_type": "i64",
            }],
            "context_koperations": [{
                "abi": "direct", "descriptor_identity": context_identity,
                "line": 3, "operation": "returnaddress",
                "signature": "ptr(i32)", "symbol": symbol(context_identity),
            }],
        },
    }
    descriptors = KOPERATIONS.inline_koperation_descriptors(records)
    assert len(descriptors) == 3
    ir = KOPERATIONS.inline_koperation_module(descriptors)
    assert all("@" + value["symbol"] in ir for value in descriptors)
    assert "movq (%rsp), $0" in ir
    assert "native_fallback" not in ir
    with tempfile.TemporaryDirectory(prefix="ebpfos-koperation-provider-test-") as tmp:
        source = pathlib.Path(tmp) / "providers.ll"
        output = pathlib.Path(tmp) / "providers.o"
        source.write_text(ir, encoding="ascii")
        compiled = subprocess.run(
            ["/usr/bin/clang", "-target", "x86_64-linux-gnu", "-O2", "-x",
             "ir", "-c", str(source), "-o", str(output)], text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        assert compiled.returncode == 0, compiled.stdout + compiled.stderr
        assert output.is_file() and output.stat().st_size > 0
    print("TARGET_KOPERATION_PROVIDERS_PASS inline=1 intrinsic=2 "
          "x86_backend=PASS native_fallback=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
