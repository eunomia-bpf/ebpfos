#!/usr/bin/env python3
"""Emit the source-graph compiler's linked non-tail caller for the KVM slice."""

import argparse
import importlib.util
import pathlib
import subprocess
import tempfile


def run(command):
    subprocess.run(command, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--role", type=lambda value: int(value, 0),
                        default=0x43414C4C524F4C45)
    args = parser.parse_args()
    root = pathlib.Path(args.root).resolve()
    source = root / "tools/component-gen/source_component_graph.py"
    spec = importlib.util.spec_from_file_location("source_component_graph", source)
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.path.insert(0, str(source.parent))
    spec.loader.exec_module(module)
    module.CALLER_SECTION = "syscall/ebpfos_component_import_call"
    module.CALLER_SYMBOL = "component_caller"
    caller = {"name": "source_caller", "return_type": "i64",
              "argument_types": ["i64"], "argument_values": ["%input"]}
    provider = {"name": "source_provider", "return_type": "i64",
                "argument_types": ["i64"]}
    source_ir = """target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
define i64 @source_caller(i64 %input) #0 {
  %provided = call i64 @source_provider(i64 %input)
  %continued = add i64 %provided, 7
  ret i64 %continued
}
declare i64 @source_provider(i64)
attributes #0 = { alwaysinline nounwind }
"""
    with tempfile.TemporaryDirectory(prefix="ebpfos-nontail-kvm-") as name:
        stage = pathlib.Path(name)
        threaded = stage / "caller-continuation.ll"
        threaded.write_text(module.thread_portal_error_ir(source_ir, caller, provider))
        wrapper = stage / "caller.c"
        wrapper.write_text(module.continuation_caller_source(
            caller, provider, 9, 7, args.role, 0x43414C4C54455354))
        run(["clang", "-target", "bpf", "-O2", "-g", "-S", "-emit-llvm",
             str(wrapper), "-o", str(stage / "wrapper.ll")])
        run(["llvm-link", "-S", str(threaded), str(stage / "wrapper.ll"),
             "-o", str(stage / "linked.ll")])
        linked = (stage / "linked.ll").read_text()
        final = stage / "caller.ll"
        final.write_text(module.source_component.inline_export_ir(
            module.normalize_portable_ir(linked, "caller.ll"), [caller, provider]))
        run(["clang", "-target", "bpf", "-O2", "-g", "-c", str(final),
             "-o", args.output])


if __name__ == "__main__":
    main()
