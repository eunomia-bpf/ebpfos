#!/usr/bin/env python3
"""Persistent discriminating tests for multi-TU generated imports."""

from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n"


def run(command: list[str], expected: str | None = None) -> str:
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    output = result.stdout + result.stderr
    if expected is None:
        assert result.returncode == 0, output
    else:
        assert result.returncode != 0, output
        assert expected in output, output
    return output


def load_module(path: pathlib.Path):
    spec = importlib.util.spec_from_file_location("source_component_graph", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def llvm_edge_tests(module) -> None:
    provider = {"name": "provided", "return_type": "i64",
                "argument_types": ["i64"]}
    caller = {"name": "caller", "return_type": "i64",
              "argument_types": ["i64"], "argument_values": ["%0"]}
    valid = """target triple = \"x86_64\"
define i64 @caller(i64 %0) {
  %2 = tail call i64 @provided(i64 %0)
  ret i64 %2
}
declare i64 @provided(i64)
"""
    edge = module.tail_import(valid, caller, provider)
    assert edge["provider"] == "provided"
    non_tail = valid.replace("ret i64 %2", "%3 = add i64 %2, 1\n  ret i64 %3")
    continuation = module.scalar_import(non_tail, caller, provider)
    assert continuation["tail"] is False
    assert continuation["lowering"] == "linked-llvm-typed-portal-continuation-v1"
    threaded = module.thread_portal_error_ir(non_tail, caller, provider)
    assert "define i64 @caller(i64 %0, ptr %ebpfos.portal.error)" in threaded
    assert "call i64 @provided(i64 %0, ptr %ebpfos.portal.error)" in threaded
    assert "%3 = add i64 %2, 1" in threaded
    computed_provider = {"name": "provided", "return_type": "i64",
                         "argument_types": ["i64", "i32"]}
    computed = """target triple = "x86_64"
define i64 @caller(i64 %0) {
  %arg = add i64 %0, 2
  %result = call i64 @provided(i64 %arg, i32 7)
  %continued = add i64 %result, 1
  ret i64 %continued
}
declare i64 @provided(i64, i32)
"""
    edge = module.scalar_import(computed, caller, computed_provider)
    assert edge["tail"] is False
    threaded_computed = module.thread_portal_error_ir(
        computed, caller, computed_provider)
    assert ("call i64 @provided(i64 %arg, i32 7, ptr %ebpfos.portal.error)"
            in threaded_computed)
    assert "%continued = add i64 %result, 1" in threaded_computed
    try:
        module.scalar_import(computed.replace("i32 7", "i64 7"), caller, computed_provider)
    except module.GraphError as exc:
        assert "argument contract mismatch" in str(exc), str(exc)
    else:
        raise AssertionError("mismatched provider argument type passed")
    outer = {"name": "outer", "return_type": "i64",
             "argument_types": ["i64"], "argument_values": ["%0"]}
    outer_ir = valid.replace("@caller", "@outer", 1).replace(
        "@provided", "@caller")
    chain = module.collapse_tail_chain([(outer_ir, outer), (valid, caller)], provider)
    assert chain["entry"] == "outer"
    assert chain["terminal_provider"] == "provided"
    assert chain["collapsed_frames"] == 2
    assert chain["live_value_continuations"] == 0
    mutants = {
        valid.replace("@provided(i64 %0)", "@provided(i64 7)", 1):
            "direct scalar SSA value",
        valid.replace("tail call i64 @provided", "tail call i32 @provided"):
            "return contract mismatch",
        valid.replace("  ret i64 %2", "  %3 = call i64 @second(i64 %0)\n  ret i64 %2") +
            "declare i64 @second(i64)\n": "one automatically discovered external import",
    }
    for text, expected in mutants.items():
        try:
            module.tail_import(text, caller, provider)
        except module.GraphError as exc:
            assert expected in str(exc), str(exc)
        else:
            raise AssertionError(f"tail-import mutant passed: {expected}")


def compiled_continuation_test(module, clang: str, llvm_link: str) -> None:
    provider = {"name": "provided", "return_type": "i64",
                "argument_types": ["i64"]}
    caller = {"name": "caller", "return_type": "i64",
              "argument_types": ["i64"], "argument_values": ["%0"]}
    source_ir = """target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
define i64 @caller(i64 %0) #0 {
  %2 = call i64 @provided(i64 %0)
  %3 = add i64 %2, 7
  ret i64 %3
}
declare i64 @provided(i64)
attributes #0 = { alwaysinline nounwind }
"""
    with tempfile.TemporaryDirectory(prefix="ebpfos-nontail-compile-") as directory:
        stage = pathlib.Path(directory)
        threaded = stage / "caller-continuation.ll"
        threaded.write_text(module.thread_portal_error_ir(source_ir, caller, provider))
        wrapper = stage / "caller.c"
        wrapper.write_text(module.continuation_caller_source(
            caller, provider, 101, 202, 0x303, 0x404))
        run([clang, "-target", "bpf", "-O2", "-g", "-S", "-emit-llvm",
             str(wrapper), "-o", str(stage / "caller-wrapper.ll")])
        run([llvm_link, "-S", str(threaded), str(stage / "caller-wrapper.ll"),
             "-o", str(stage / "caller-linked.ll")])
        linked = (stage / "caller-linked.ll").read_text()
        final_ir = stage / "caller.ll"
        final_ir.write_text(module.source_component.inline_export_ir(
            module.normalize_portable_ir(linked, "caller.ll"), [caller, provider]))
        run([clang, "-target", "bpf", "-O2", "-g", "-c", str(final_ir),
             "-o", str(stage / "caller.bpf.o")])
        record = module.program_record(stage / "caller.bpf.o", module.CALLER_SECTION,
                                       {module.IMPORT_MAP, module.PORTAL_KFUNC})
        assert record["instructions"] > 0
    computed_provider = {"name": "provided", "return_type": "i64",
                         "argument_types": ["i64", "i32"]}
    computed_ir = """target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
define i64 @caller(i64 %0) #0 {
  %arg = add i64 %0, 2
  %result = call i64 @provided(i64 %arg, i32 7)
  %continued = add i64 %result, 1
  ret i64 %continued
}
declare i64 @provided(i64, i32)
attributes #0 = { alwaysinline nounwind }
"""
    with tempfile.TemporaryDirectory(prefix="ebpfos-computed-import-") as directory:
        stage = pathlib.Path(directory)
        (stage / "caller-continuation.ll").write_text(
            module.thread_portal_error_ir(computed_ir, caller, computed_provider))
        (stage / "caller.c").write_text(module.continuation_caller_source(
            caller, computed_provider, 101, 202, 0x303, 0x404))
        run([clang, "-target", "bpf", "-O2", "-g", "-S", "-emit-llvm",
             str(stage / "caller.c"), "-o", str(stage / "wrapper.ll")])
        run([llvm_link, "-S", str(stage / "caller-continuation.ll"),
             str(stage / "wrapper.ll"), "-o", str(stage / "linked.ll")])
        (stage / "caller.ll").write_text(module.source_component.inline_export_ir(
            module.normalize_portable_ir((stage / "linked.ll").read_text(), "caller.ll"),
            [caller, computed_provider]))
        run([clang, "-target", "bpf", "-O2", "-g", "-c",
             str(stage / "caller.ll"), "-o", str(stage / "caller.bpf.o")])
        assert module.program_record(stage / "caller.bpf.o", module.CALLER_SECTION,
                                     {module.IMPORT_MAP, module.PORTAL_KFUNC})["instructions"] > 0
    narrowed_provider = {"name": "provided", "return_type": "i32",
                         "argument_types": ["i64"]}
    narrowed_ir = """target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
define i64 @caller(i64 %0) #0 {
  %result = call i32 @provided(i64 %0)
  %wide = zext i32 %result to i64
  %continued = add i64 %wide, 1
  ret i64 %continued
}
declare i32 @provided(i64)
attributes #0 = { alwaysinline nounwind }
"""
    with tempfile.TemporaryDirectory(prefix="ebpfos-narrowed-import-") as directory:
        stage = pathlib.Path(directory)
        (stage / "caller-continuation.ll").write_text(
            module.thread_portal_error_ir(narrowed_ir, caller, narrowed_provider))
        (stage / "caller.c").write_text(module.continuation_caller_source(
            caller, narrowed_provider, 101, 202, 0x303, 0x404))
        run([clang, "-target", "bpf", "-O2", "-g", "-S", "-emit-llvm",
             str(stage / "caller.c"), "-o", str(stage / "wrapper.ll")])
        run([llvm_link, "-S", str(stage / "caller-continuation.ll"),
             str(stage / "wrapper.ll"), "-o", str(stage / "linked.ll")])
        (stage / "caller.ll").write_text(module.source_component.inline_export_ir(
            module.normalize_portable_ir((stage / "linked.ll").read_text(), "caller.ll"),
            [caller, narrowed_provider]))
        run([clang, "-target", "bpf", "-O2", "-g", "-c",
             str(stage / "caller.ll"), "-o", str(stage / "caller.bpf.o")])
        assert module.program_record(stage / "caller.bpf.o", module.CALLER_SECTION,
                                     {module.IMPORT_MAP, module.PORTAL_KFUNC})["instructions"] > 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--tool", required=True)
    parser.add_argument("--package", required=True)
    parser.add_argument("--kernel-out", required=True)
    parser.add_argument("--inventory", required=True)
    parser.add_argument("--spec", required=True)
    parser.add_argument("--root-contract", required=True)
    parser.add_argument("--clang", required=True)
    parser.add_argument("--llvm-extract", required=True)
    parser.add_argument("--llvm-link", required=True)
    parser.add_argument("--bpftool", required=True)
    parser.add_argument("--test-hold-iterations", type=int, required=True)
    args = parser.parse_args()
    root = pathlib.Path(args.root).resolve()
    tool = pathlib.Path(args.tool).resolve()
    package = pathlib.Path(args.package).resolve()
    module = load_module(tool)
    llvm_edge_tests(module)
    compiled_continuation_test(module, args.clang, args.llvm_link)

    manifest = json.loads((package / "source-graph.manifest.json").read_text())
    assert manifest["continuation_lowering"]["lowering"] == \
        "source-proven-scalar-tail-chain-to-typed-call-v1"
    assert manifest["continuation_lowering"]["collapsed_frames"] == 1
    assert manifest["counts"] == {
        "canonical_bpf": 2, "generated_imports": 1, "koperation": 0,
        "remaining_tu_entities_closed": False, "selected_functions": 2,
        "translation_units": 2, "unknown": 0,
    }
    assert manifest["boundary"]["native_fallback"] == 0
    assert manifest["boundary"]["x86_instruction_lifter"] == "audit-only-not-used"
    assert manifest["boundary"]["test_oracle"] == {
        "iterations": args.test_hold_iterations,
        "kind": "canonical-bpf-bounded-pacing",
    }
    wrapper = (package / "provider-wrapper.c").read_text()
    assert ("#pragma clang loop unroll(disable)" in wrapper) == bool(
        args.test_hold_iterations
    )
    assert manifest["provider"]["program"]["relocations"] == []
    assert manifest["caller"]["program"]["relocations"] == [
        "bpf_ebpfos_executor_root_call", "ebpfos_executor_import_manifest"
    ]
    caller_object = (package / "caller.bpf.o").read_bytes()
    assert b"ZSTD_isError" not in caller_object
    assert manifest["edge"]["provider"] == manifest["import"]["symbol"]
    tool_text = tool.read_text(encoding="utf-8")
    for forbidden in ("ZSTD_isError", "zstd_is_error", "zstd_common.c",
                      "zstd_decompress_module.c"):
        assert forbidden not in tool_text

    base = ["python3", str(tool), "generate", "--root", str(root),
            "--kernel", str(root / "kernel"), "--kernel-out", args.kernel_out,
            "--inventory", args.inventory, "--root-contract", args.root_contract,
            "--clang", args.clang, "--llvm-extract", args.llvm_extract,
            "--llvm-link", args.llvm_link, "--bpftool", args.bpftool]
    base.extend(["--test-hold-iterations", str(args.test_hold_iterations)])
    original_spec = json.loads(pathlib.Path(args.spec).read_text())
    with tempfile.TemporaryDirectory(prefix="ebpfos-source-graph-mutants-") as directory:
        temporary = pathlib.Path(directory)
        wrong_provider = {**original_spec,
                          "provider": {**original_spec["provider"],
                                       "export": "ZSTD_versionNumber"}}
        wrong_path = temporary / "wrong-provider.json"
        wrong_path.write_text(canonical(wrong_provider), encoding="ascii")
        run([*base, "--spec", str(wrong_path), "--output", str(temporary / "wrong")],
            "caller/provider return contract mismatch")

        changed = temporary / "changed-package"
        shutil.copytree(package, changed)
        contract = json.loads((changed / "caller.contract.json").read_text())
        contract["imports"][0]["method_id"] ^= 1
        (changed / "caller.contract.json").write_text(canonical(contract), encoding="ascii")
        verify = [item if item != "generate" else "verify" for item in base]
        run([*verify, "--spec", args.spec, "--output", str(changed)],
            "source graph recorded artifact mismatch: caller.contract.json")

    print("SOURCE_COMPONENT_GRAPH_MUTANTS_PASS non_tail_continuation=PRESERVED "
          "literal_operand=REJECTED signature_mismatch=REJECTED duplicate_import=REJECTED "
          "provider_mismatch=REJECTED stale_binding=REJECTED unresolved_native_address=ABSENT "
          "koperation=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
