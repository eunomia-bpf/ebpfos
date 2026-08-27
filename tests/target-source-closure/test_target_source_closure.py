#!/usr/bin/env python3
"""Focused fail-closed regressions for complete tinyconfig IR lowering."""

from __future__ import annotations

import importlib.util
import pathlib
import subprocess
import sys
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
SPEC = importlib.util.spec_from_file_location(
    "target_source_closure",
    ROOT / "tools/component-gen/target_source_closure.py")
assert SPEC is not None and SPEC.loader is not None
CLOSURE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CLOSURE)


WIDE_ASM = """\
; ModuleID = 'wide-asm'
source_filename = "wide-asm.c"
target triple = "x86_64-linux-gnu"

%struct.va = type { i32, i32, ptr }

define i64 @wide_asm(i64 %a, i64 %b, i64 %c, i64 %d, i64 %e, i64 %f) {
entry:
  %sp = call i64 @llvm.read_register.i64(metadata !0)
  call void @llvm.write_register.i64(metadata !0, i64 %sp)
  %result = call i64 asm sideeffect "opaque", "=r,r,r,r,r,r,r,~{memory}"(i64 %a, i64 %b, i64 %c, i64 %d, i64 %e, i64 %f)
  ret i64 %result
}

declare i64 @llvm.read_register.i64(metadata)
declare void @llvm.write_register.i64(metadata, i64)

define { i64, i64 } @pair(i64 %value) {
entry:
  %pair0 = insertvalue { i64, i64 } poison, i64 %value, 0
  %pair1 = insertvalue { i64, i64 } %pair0, i64 9, 1
  ret { i64, i64 } %pair1
}

define i64 @use_pair(i64 %value) {
entry:
  %pair = call { i64, i64 } @pair(i64 %value)
  %second = extractvalue { i64, i64 } %pair, 1
  ret i64 %second
}

define i64 @wide_indirect(ptr %target, i64 %a, i64 %b, i64 %c, i64 %d, i64 %e, i64 %f) {
entry:
  %result = call i64 %target(i64 %a, i64 %b, i64 %c, i64 %d, i64 %e, i64 %f)
  ret i64 %result
}

define internal i32 @variadic_value(i32 %value, ...) {
entry:
  %cursor = alloca [1 x %struct.va], align 8
  call void @llvm.va_start(ptr %cursor)
  call void @llvm.va_end(ptr %cursor)
  ret i32 %value
}

define i32 @use_variadic(i32 %value) {
entry:
  %result = call i32 (i32, ...) @variadic_value(i32 %value, i64 11)
  ret i32 %result
}

define ptr @context_read() {
entry:
  %address = call ptr @llvm.returnaddress(i32 0)
  ret ptr %address
}

define i8 @signed_divide(i8 %value) {
entry:
  %quotient = sdiv i8 %value, 2
  ret i8 %quotient
}

define i64 @wide_math(i64 %left, i64 %right) {
entry:
  %left128 = zext i64 %left to i128
  %right128 = zext i64 %right to i128
  %product = mul nuw i128 %left128, %right128
  %shifted = lshr i128 %product, 32
  %result = trunc i128 %shifted to i64
  ret i64 %result
}

define i1 @overflow_math(i64 %left, i64 %right) {
entry:
  %pair = call { i64, i1 } @llvm.umul.with.overflow.i64(i64 %left, i64 %right)
  %overflow = extractvalue { i64, i1 } %pair, 1
  ret i1 %overflow
}

define i32 @count_bits(i32 %value) {
entry:
  %leading = call i32 @llvm.ctlz.i32(i32 %value, i1 false)
  %trailing = call i32 @llvm.cttz.i32(i32 %value, i1 false)
  %result = add i32 %leading, %trailing
  ret i32 %result
}

define void @copy_va_list(ptr %destination, ptr %source) {
entry:
  call void @llvm.va_copy(ptr %destination, ptr %source)
  call void @llvm.va_end(ptr %destination)
  ret void
}

declare ptr @llvm.returnaddress(i32 immarg)
declare { i64, i1 } @llvm.umul.with.overflow.i64(i64, i64)
declare i32 @llvm.ctlz.i32(i32, i1 immarg)
declare i32 @llvm.cttz.i32(i32, i1 immarg)

declare i64 @by_value(ptr byval(%struct.va) align 8)

define i64 @use_by_value(ptr %source) {
entry:
  %result = call i64 @by_value(ptr byval(%struct.va) align 8 %source)
  ret i64 %result
}

declare void @llvm.va_start(ptr)
declare void @llvm.va_end(ptr)
declare void @llvm.va_copy(ptr, ptr)

!llvm.named.register.rsp = !{!0}
!0 = !{!"rsp"}
"""


def main() -> int:
    (portable, obligations, imports, wide, variadic, registers,
     aggregates, indirect, context, pointer_abi,
     i128) = CLOSURE.portable_ir(WIDE_ASM, "wide-asm.ll")
    assert len(obligations) == 1
    obligation = obligations[0]
    assert obligation["abi"] == "typed-frame"
    assert obligation["signature"] == "i64(i64,i64,i64,i64,i64,i64)"
    assert obligation["qualifiers"] == "sideeffect"
    assert obligation["template"] == "opaque"
    assert obligation["constraints"] == "=r,r,r,r,r,r,r,~{memory}"
    assert obligation["argument_profile"] == [
        "dynamic:i64:dynamic:i64" for _ in range(6)]
    assert all(item["value_kind"] == "dynamic"
               for item in obligation["arguments"])
    assert " asm " not in portable
    assert "declare void @__ebpfos_koperation_" in portable
    assert "alloca { i64, i64, i64, i64, i64, i64, i64 }" in portable
    assert "call void @__ebpfos_koperation_" in portable
    assert {item["source_symbol"] for item in imports} == {
        "sdiv", "llvm.ctlz.i32", "llvm.cttz.i32",
        "llvm.umul.with.overflow.i64"}
    assert {item["kind"] for item in imports} == {
        "canonical-bpf-import", "canonical-llvm-scalar-component",
        "canonical-llvm-overflow-component"}
    assert {item["kind"] for item in variadic} == {
        "canonical-variadic-definition", "canonical-variadic-cursor",
        "typed-variadic-component-frame", "canonical-va-list-component"}
    assert "%ebpfos.component.call.vararg.1 = alloca" not in portable
    assert "@__ebpfos_component_vararg_frame_" in portable
    assert 'section ".data..percpu", align 8' in portable
    assert "%ebpfos.component.call.vararg.1 = getelementptr inbounds" in portable
    assert "define dso_local i32 @variadic_value(i32 %value, ptr noundef %ebpfos.vararg.frame)" in portable
    definition = next(item for item in variadic
                      if item["kind"] == "canonical-variadic-definition")
    assert definition["source_linkage"] == "internal"
    assert definition["successor_linkage"] == "dso_local"
    assert "@llvm.va_start" not in portable
    assert "@llvm.va_end" not in portable
    assert "@llvm.va_copy" not in portable
    assert len(aggregates) == 1 and aggregates[0]["symbol"] == "pair"
    assert "define void @pair(ptr noundef %ebpfos.aggregate.result" in portable
    assert "call void @pair(ptr nonnull %ebpfos.component.call.aggregate.1" in portable
    assert len(indirect) == 1
    assert indirect[0]["kind"] == "typed-indirect-component-portal"
    assert "call i64 @__ebpfos_component_indirect_" in portable
    assert len(context) == 1 and context[0]["operation"] == "returnaddress"
    assert "@llvm.returnaddress" not in portable
    assert {item["kind"] for item in pointer_abi} == {
        "typed-byval-component-copy"}
    assert "byval(" not in portable
    assert "call void @__ebpfos_component_byval_copy_" in portable
    assert {item["operation"] for item in i128} == {"mul", "lshr"}
    assert " mul " not in portable or "mul i128" not in portable
    assert "lshr i128" not in portable
    assert "@llvm.umul.with.overflow" not in portable
    assert "@llvm.ctlz" not in portable and "@llvm.cttz" not in portable
    assert {item["symbol"] for item in wide} == {"wide_asm", "wide_indirect"}
    assert len(registers) == 2
    assert {item["operation"] for item in registers} == {"read", "write"}
    assert all(item["register"] == "rsp" for item in registers)
    assert "llvm.read_register" not in portable
    assert "llvm.write_register" not in portable
    assert "!llvm.named.register" not in portable

    clang = pathlib.Path("/usr/bin/clang")
    assert clang.is_file()
    with tempfile.TemporaryDirectory(prefix="ebpfos-closure-frame-") as directory:
        output = pathlib.Path(directory) / "wide-asm.bpf.o"
        result = subprocess.run(
            [str(clang), "-target", "bpf", "-O2", "-g", "-Xclang",
             "-disable-llvm-passes", "-x", "ir", "-c", "-", "-o",
             str(output)], input=portable, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        assert result.returncode == 0, result.stdout + result.stderr
        assert output.is_file() and output.stat().st_size > 0

    print("TARGET_SOURCE_CLOSURE_PASS wide_inline_asm=typed-frame "
          "named_register=verified-koperation native_fallback=0 "
          "bpf_backend=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
