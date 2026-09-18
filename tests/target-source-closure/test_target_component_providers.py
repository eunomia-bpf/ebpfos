#!/usr/bin/env python3
"""Compile every admitted canonical tinyconfig provider semantic family."""

from __future__ import annotations

import importlib.util
import pathlib
import subprocess
import sys
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
SPEC = importlib.util.spec_from_file_location(
    "target_component_providers",
    ROOT / "tools/component-gen/target_component_providers.py")
assert SPEC is not None and SPEC.loader is not None
PROVIDERS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROVIDERS)


def descriptor(symbol: str, kind: str, **values: object) -> dict[str, object]:
    return {"symbol": symbol, "kind": kind,
            "descriptor_identity": "sha256:" + "1" * 64, **values}


def provider(value: dict[str, object]) -> dict[str, object]:
    return {"id": "sha256:" + "2" * 64, "symbol": value["symbol"],
            "descriptor_identities": [value["descriptor_identity"]],
            "semantic_descriptor": value}


def main() -> int:
    values = [
        descriptor("memory_set", "canonical-bpf-import",
                   source_symbol="llvm.memset.p0.i64"),
        descriptor("memory_copy", "canonical-bpf-import",
                   source_symbol="llvm.memcpy.p0.p0.i64"),
        descriptor("memory_move", "canonical-bpf-import",
                   source_symbol="llvm.memmove.p0.p0.i64"),
        descriptor("signed_divide_i64", "canonical-bpf-import", source_symbol="sdiv"),
        descriptor("signed_remainder_i32", "canonical-bpf-import", source_symbol="srem"),
        descriptor("leading_zeroes", "canonical-llvm-scalar-component",
                   source_symbol="llvm.ctlz.i64"),
        descriptor("unsigned_add_overflow", "canonical-llvm-overflow-component",
                   source_symbol="llvm.uadd.with.overflow.i64"),
        descriptor("signed_add_overflow", "canonical-llvm-overflow-component",
                   source_symbol="llvm.sadd.with.overflow.i64"),
        descriptor("unsigned_mul_overflow", "canonical-llvm-overflow-component",
                   source_symbol="llvm.umul.with.overflow.i64"),
        descriptor("i128_add", "canonical-i128-component", operation="add"),
        descriptor("i128_mul", "canonical-i128-component", operation="mul"),
        descriptor("i128_shift", "canonical-i128-component", operation="lshr"),
        descriptor("i128_sgt", "canonical-i128-component", operation="icmp.sgt"),
        descriptor("i128_sle", "canonical-i128-component", operation="icmp.sle"),
        descriptor("indirect", "typed-indirect-component-portal",
                   return_type="i64", types=["ptr", "i64", "i32", "ptr", "i64", "i32"]),
        descriptor("vararg", "typed-variadic-component-frame",
                   source_symbol="print_value", return_type="i32",
                   types=["ptr", "i32", "i64"]),
        descriptor("vararg_wide", "typed-variadic-component-frame",
                   source_symbol="wide_value", return_type="ptr",
                   types=["ptr", "ptr", "i32", "ptr", "ptr", "i64"]),
        descriptor("cursor_start", "canonical-variadic-cursor",
                   source_symbol="print_value", operation="start"),
        descriptor("cursor_end", "canonical-variadic-cursor",
                   source_symbol="print_value", operation="end"),
        descriptor("va_copy", "canonical-va-list-component",
                   source_symbol="llvm.va_copy"),
        descriptor("va_end", "canonical-va-list-component",
                   source_symbol="llvm.va_end"),
    ]
    definitions = {
        "print_value": {
            "symbol": "print_value", "return_type": "i32",
            "fixed_arguments": ["ptr %format"],
        },
        "wide_value": {
            "symbol": "wide_value", "return_type": "ptr",
            "fixed_arguments": ["ptr %a", "ptr %b", "i32 %c", "ptr %d", "ptr %e"],
        },
    }
    wide = {
        "wide_value": {"symbol": "wide_value", "return_type": "ptr",
                       "types": ["ptr", "ptr", "i32", "ptr", "ptr", "ptr"]},
    }
    provider_values = [provider(value) for value in values]
    chunks = ["source_filename = \"provider-test\"\n",
              "target triple = \"bpf\"\n\n",
              PROVIDERS.variadic_declarations(provider_values, definitions, wide)]
    for value in provider_values:
        chunks.append(PROVIDERS.emit_provider(value, definitions, wide))
    ir = "".join(chunks)
    assert " asm " not in ir
    assert "call i64 %target(ptr %arguments)" in ir
    assert "store ptr %backing, ptr %registers.pointer" in ir
    assert "@print_value(ptr %portal.arg.0, ptr %backing)" in ir
    assert "@wide_value(ptr %wide.frame)" in ir
    assert "%backing = alloca" not in ir
    assert "__ebpfos_component_vararg_backing_" in ir
    assert 'section ".data..percpu", align 16' in ir
    assert "define internal i64 @__ebpfos_component_memset_loop" in ir
    assert "inttoptr (i64 181 to ptr)" in ir
    assert "icmp ule i64 %length, 67108864" in ir

    with tempfile.TemporaryDirectory(prefix="ebpfos-provider-test-") as directory:
        source = pathlib.Path(directory) / "providers.ll"
        output = pathlib.Path(directory) / "providers.bpf.o"
        source.write_text(ir, encoding="utf-8")
        verified = subprocess.run(
            ["/usr/bin/opt-18", "-passes=verify", "-disable-output", str(source)],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        assert verified.returncode == 0, verified.stdout + verified.stderr
        compiled = subprocess.run(
            ["/usr/bin/clang", "-target", "bpf", "-O2", "-g", "-Xclang",
             "-disable-llvm-passes", "-c", "-mllvm", "-bpf-stack-size=32768",
             str(source), "-o", str(output)], text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        assert compiled.returncode == 0, compiled.stdout + compiled.stderr
        assert output.is_file() and output.stat().st_size > 0
        disassembled = subprocess.run(
            ["/usr/bin/llvm-objdump-18", "-dr", str(output)], text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        assert disassembled.returncode == 0, disassembled.stderr
        assert "call 0xb5" in disassembled.stdout

    print("TARGET_COMPONENT_PROVIDERS_PASS semantic_families=ALL "
          "llvm_verifier=PASS bpf_backend=PASS native_fallback=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
