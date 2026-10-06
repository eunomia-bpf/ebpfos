#!/usr/bin/env python3
"""Census each defined function of a pinned Clang LTO link unit.

The default syscall load probe binds bounded pointer inputs to synthetic map
state. Fentry mode uses target-BTF-typed arguments. Both measure verifier
admission, not live Linux-object execution.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from preflight import blocked_functions

ROOT = Path(__file__).resolve().parents[3]
# native_calls counts emitted native dispatch sites. Runtime D_L needs the
# indirect pass's counter map read during a composed workload.
FIELDS = ("link_unit", "id", "function", "source", "internal_calls",
          "internal_callees",
          "donor_calls", "indirect_calls", "asm_sites", "closure_defs",
          "native_imports", "missing_btf_fallbacks", "compiled_exports",
          "native_calls",
          "bpf_codegen", "guest_load", "verified", "first_failure",
          "koperation_classes", "evidence")


def command(argv, log, env=None, timeout=120):
    with log.open("w") as output:
        try:
            result = subprocess.run([str(arg) for arg in argv], cwd=ROOT,
                                    env=env, stdout=output,
                                    stderr=subprocess.STDOUT, timeout=timeout)
            return result.returncode
        except subprocess.TimeoutExpired:
            output.write("TIMEOUT\n")
            return 124


def snapshot_header(revision, source, destination):
    if subprocess.check_output(
            ["git", "ls-tree", "--name-only", revision, "--", source], cwd=ROOT).strip():
        destination.write_bytes(subprocess.check_output(
            ["git", "show", f"{revision}:{source}"], cwd=ROOT))
    else:
        destination.unlink(missing_ok=True)


def snapshot_plugin(revision, source, output, log, extra_libraries=()):
    path = output.with_suffix(".cpp")
    path.write_bytes(subprocess.check_output(
        ["git", "show", f"{revision}:{source}"], cwd=ROOT))
    if source == "tools/componentizer/plan/x86_ir_pass.cpp":
        # Reused snapshot directories must take headers from the same revision
        # as the pass, including revisions before C++ KOperation generation.
        for name in ("asm_lifter.h", "asm_string_store.h", "asm_stack_call.h", "koperation_data.h",
                     "koperation_result.h"):
            snapshot_header(revision, "tools/componentizer/plan/" + name,
                            output.parent / name)
        extra_libraries = (*extra_libraries, "mc", "mcparser")
    flags = subprocess.check_output(
        ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "passes",
         *extra_libraries],
        text=True).split()
    if command(["clang++", "-fPIC", "-shared", path, "-o", output,
                *flags, "-Wl,-z,defs"], log, timeout=180):
        raise RuntimeError(f"cannot build {source}: {log}")


def snapshot_mc_probe(revision, output, log):
    source = output.with_suffix(".cpp")
    source.write_bytes(subprocess.check_output(
        ["git", "show", f"{revision}:tools/componentizer/plan/mc_form_probe.cpp"],
        cwd=ROOT))
    for name in ("asm_lifter.h", "asm_string_store.h", "asm_stack_call.h"):
        snapshot_header(revision, "tools/componentizer/plan/" + name,
                        output.parent / name)
    flags = subprocess.check_output(
        ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "mc",
         "mcparser"], text=True).split()
    if command(["clang++", source, "-o", output, *flags, "-Wl,-z,defs"],
               log, timeout=180):
        raise RuntimeError(f"cannot build MC form probe: {log}")


def emit_koperation_data(plugin, module, out, env=None):
    """Run the pinned lifter's C++ data pass; Python emits no compiler data."""
    if command(["opt", "-load-pass-plugin=" + str(plugin),
                "-passes=p-x86-koperation-data,verify", "-disable-output", module],
               out / "koperation-data.log",
               {**(os.environ if env is None else env),
                "P_X86_KOP_DATA_OUT": str(out / "koperation-data")},
               timeout=900):
        raise RuntimeError("C++ KOperation data emission failed")


def koperation_ids_environment(path):
    """A supplied image table replaces inherited descriptor IDs."""
    ids = {key: "0" for key in os.environ
           if key.startswith("P_X86_KOP_") and key.endswith("_BTF_ID")}
    with path.open() as stream:
        for name, ident in csv.reader(stream, delimiter="\t"):
            ids["P_X86_KOP_" + name.upper() + "_BTF_ID"] = ident
    return ids


def prepare_koperation_inputs(plugin, module, image, table, out):
    """Orchestrate C++ data/inventory and libbpf image-ID discovery."""
    out.mkdir(parents=True, exist_ok=True)
    # An optional descriptor absent from this image must stay absent, even
    # when the caller's environment holds IDs from a previous image.
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("P_X86_KOP_")}
    emit_koperation_data(plugin, module, out, env)
    ids = out / "koperation-ids.tsv"
    with ids.open("w") as output, (out / "koperation-ids.log").open("w") as log:
        subprocess.run(["sh", str(ROOT / "tools/componentizer/plan/koperation_image_ids.sh"),
                        str(image), str(out / "koperation-data/btf-bindings.tsv")],
                       cwd=ROOT, env=env, stdout=output, stderr=log, check=True)
    env.update(koperation_ids_environment(ids))
    env.update(P_X86_TABLE=str(table), P_X86_RECORD=str(out / "whole-forms.tsv"),
               P_X86_READY_RECORD=str(out / "whole-ready.tsv"))
    if command(["opt", "-load-pass-plugin=" + str(plugin),
                "-passes=p-x86-inventory,verify", "-disable-output", module],
               out / "koperation-inventory.log", env, timeout=900):
        raise RuntimeError("C++ KOperation inventory failed")
    return ids


def snapshot_splitter(revision, output, log):
    source = output.with_suffix(".cpp")
    source.write_bytes(subprocess.check_output(
        ["git", "show", f"{revision}:tools/componentizer/whole_kernel/split.cpp"],
        cwd=ROOT))
    flags = subprocess.check_output(
        ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "irreader",
         "bitwriter", "transformutils", "ipo"], text=True).split()
    if command(["clang++", "-g", "-rdynamic", source, "-o", output,
                *flags, "-Wl,-z,defs"], log, timeout=180):
        raise RuntimeError(f"cannot build pinned splitter: {log}")


def matching_btf_functions(image, out):
    """Use the C++ cut pass to inventory FUNC names in the actual image."""
    elf = out / "btf-vmlinux"
    names = out / "native-btf-functions.txt"
    helper = out / "cut-authority"
    with elf.open("wb") as output, (out / "extract-vmlinux.log").open("w") as log:
        subprocess.run(["sh", str(ROOT / "kernel/scripts/extract-vmlinux"),
                        str(image)], stdout=output, stderr=log, check=True)
    try:
        if command([ROOT / "tools/componentizer/imports/build-cut-register.sh",
                    helper],
                   out / "btf-functions-build.log"):
            raise RuntimeError("cannot build matching-image C++ cut authority")
        if command([helper, "--btf-functions", elf, names],
                   out / "btf-functions.log"):
            raise RuntimeError("cannot read matching-image BTF functions")
    finally:
        elf.unlink(missing_ok=True)
    return names


def failure(stage, detail):
    if "TIMEOUT" in detail:
        return stage + "_timeout"
    patterns = (
        ("unmapped_inline_asm", r"invalid register/token name|invalid operand for instruction|unrecognized opcode|unknown directive|inline asm"),
        ("bpf_call_abi", r"too many arguments|stack arguments are not supported"),
        ("builtin_memcpy", r"built-in function 'mem(?:cpy|set)' is not supported"),
        ("bpf_return_abi", r"only small returns supported|aggregate returns are not supported"),
        ("backend_select", r"Cannot select|couldn't allocate output register"),
        ("layout_mismatch", r"layout mismatch"),
        ("llvm_error", r"LLVM ERROR|PLEASE submit a bug report"),
    )
    for name, pattern in patterns:
        if re.search(pattern, detail, re.I):
            return name
    return stage + "_failed"


def canonicalize_bpf_assembly(path):
    # LLVM 18 prints a 32-bit source move as "rX = wY" in the fallback
    # assembly. BPF's ALU32 move is spelled "wX = wY" and zero-extends rX.
    assembly = path.read_text()
    revised, count = re.subn(r"(?m)^([ \t]*)r(\d+) = w(\d+)([ \t]*(?:#.*)?)$",
                             r"\1w\2 = w\3\4", assembly)
    if count:
        path.write_text(revised)
    return count


def codegen_command(argv, log, stackframes=None, env=None, timeout=120):
    """Lower static stack snapshots on every backend path, including retries."""
    argv = list(argv)
    if stackframes and str(argv[0]) == "llc":
        source = Path(argv[-3])
        lowered = source.with_name(source.stem + "-static-stack.bc")
        pass_log = Path(log).with_name("static-stack-" + Path(log).name)
        rc = command(["opt", "-load-pass-plugin=" + str(stackframes),
                      "-passes=p-dead-stackframes,verify", source, "-o", lowered],
                     pass_log, env, timeout)
        if rc:
            Path(log).write_text("static_stack_lowering_failed; see " + pass_log.name + "\n")
            return rc
        if "V_STATIC_STACK_REMOVED\t" in pass_log.read_text():
            argv[-3] = lowered
        else:
            lowered.unlink()
    return command(argv, log, env, timeout)


def retry_lowered_codegen(source, obj, plugins, passes, label, folder,
                          stackframes=None):
    """Retry unsupported backend intrinsics as explicit ordinary BPF operations."""
    lowered = folder / (label + ".bc")
    argv = ["opt"] + ["-load-pass-plugin=" + str(plugin) for plugin in plugins]
    argv += ["-passes=" + ",".join((*passes, "verify")), source, "-o", lowered]
    if command(argv, folder / (label + ".log"), timeout=90):
        return 1
    rc = codegen_command(["llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
                  lowered, "-o", obj], folder / ("codegen-" + label + ".log"), stackframes, timeout=90)
    if rc and "Not supported instr: <MCInst 26>" in \
            (folder / ("codegen-" + label + ".log")).read_text(errors="replace"):
        assembly = folder / ("codegen-" + label + ".s")
        rc = codegen_command(["llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=asm",
                      lowered, "-o", assembly],
                     folder / ("codegen-" + label + "-asm.log"), stackframes, timeout=90)
        if not rc:
            count = canonicalize_bpf_assembly(assembly)
            if count:
                with (folder / ("codegen-" + label + "-asm.log")).open("a") as output:
                    output.write(f"canonicalized_mov32={count}\n")
            rc = command(["llvm-mc", "-triple=bpf", "-mcpu=v3",
                          "-filetype=obj", assembly, "-o", obj],
                         folder / ("codegen-" + label + "-mc.log"), timeout=90)
    return rc


def compile_unit(row, base, plugins, bound_pairs, p_table, runtime,
                 kop_env, normalize_btf_lines=False,
                 prune_dead_data=False, pack_defined_abi=False,
                 pack_defined_return=False, lower_wide_mul_compare=False,
                 machine_imports=False, irq_pairs=False, checked_output_root=0,
                 constant_callbacks=False, checked_root_mode="first-output",
                 checked_root_entries=1, entry_mode="syscall",
                 entry_pointer_fields=False, entry_pointer_graph=False,
                 entry_graph_arguments=False, entry_inline_target=False,
                 optimize_entry=False, prune_dead_entry=False,
                 lower_cttz=False, lower_dynamic_memset=False,
                 root_after_lowering=False, native_addresses=None,
                 component_exports=None):
    ident = row["id"]
    active_callbacks = constant_callbacks and (
        int(row["constant_callback_args"]) > 0 or int(row["indirect_calls"]) > 0)
    folder = base / "work" / ident
    folder.mkdir(parents=True, exist_ok=True)
    current = Path(row["unit"])
    stages = [
        ("entry", ["opt", "-load-pass-plugin=" + str(plugins["f"]),
                   "-passes=f-unit,verify", current, "-o", folder / "entry.bc"],
         {"F_COMPONENT_MODE": "closure", "F_COMPONENT_FUNCTION": row["function"],
          "F_ENTRY_SECTION": "syscall" if entry_mode == "dual" else entry_mode,
          **({"F_DUAL_ENTRY": "1"} if entry_mode == "dual" else {})}),
        ("p_lower", ["opt", "-load-pass-plugin=" + str(plugins["p"]),
                     "-passes=p-x86-lower,p-x86-aggregate-imports,globaldce,verify",
                     folder / ("sections.bc" if "sections" in plugins else
                               "machine.bc" if machine_imports else
                               "root-bound.bc" if checked_output_root and root_after_lowering else
                               "root.bc" if checked_output_root else "entry.bc"),
                     "-o", folder / "p.bc"],
         {"P_X86_TABLE": str(p_table), **kop_env}),
        ("u_bound", ["opt", "-load-pass-plugin=" + str(plugins["u"]),
                     "-passes=u-bound-imports,verify",
                     folder / ("pruned.bc" if prune_dead_data else
                               "root.bc" if checked_output_root and root_after_lowering else "p.bc"),
                     "-o", folder / "u.bc"],
         {"U_BOUND_PAIRS": str(bound_pairs)}),
        ("arena_link", ["llvm-link", folder / ("context.bc" if "context" in plugins else "u.bc"), runtime,
                        "-o", folder / "linked.bc"], {}),
        ("arena_abi", ["opt", "-load-pass-plugin=" + str(plugins["abi"]),
                       "-passes=" + ("ebpfos-pack-defined-return,"
                                     if pack_defined_return else "") +
                       ("ebpfos-pack-defined-abi,"
                                     if pack_defined_abi else "") +
                       ("ebpfos-lower-wide-mul-compare,"
                                     if lower_wide_mul_compare else "") +
                       "ebpfos-lower-const-tables,ebpfos-arena-abi,verify",
                       folder / "linked.bc",
                       "-o", folder / "abi.bc"], {}),
        ("codegen", ["llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
                     folder / ("optimized.bc" if optimize_entry else
                               "inline.bc" if entry_inline_target else
                               "callbacks.bc" if active_callbacks else
                               "irq.bc" if irq_pairs else "abi.bc"),
                     "-o", base / "objects" / (ident + ".o")], {}),
    ]
    if "indirect" in plugins:
        stage = next(item for item in stages if item[0] == "arena_abi")
        stage[1].insert(1, "-load-pass-plugin=" + str(plugins["indirect"]))
        passes = next(i for i, arg in enumerate(stage[1])
                      if str(arg).startswith("-passes="))
        stage[1][passes] = stage[1][passes].replace(
            "-passes=", "-passes=ebpfos-indirect-dispatch,", 1)
        stage[2].update(EBPFOS_NATIVE_ADDRESSES=str(native_addresses),
                        U_BOUND_PAIRS=str(bound_pairs))
        if component_exports:
            stage[2]["EBPFOS_COMPONENT_EXPORTS"] = str(component_exports)
    if irq_pairs:
        stages.insert(-1, ("irq_pairs", [
            "opt", "-load-pass-plugin=" + str(plugins["irq"]),
            "-passes=u-irq-pairs,globaldce,verify", folder / "abi.bc",
            "-o", folder / "irq.bc"], {}))
    if active_callbacks:
        public_api = "f_probe_entry,f_probe_fent,f_probe_license,ebpfos_component_arena,i_native_calls"
        if checked_output_root:
            public_api += ",p_entry_root"
        stages.insert(-1, ("constant_callbacks", [
            # Specialization can leave unreachable zero-length subprograms.
            # Remove them before libbpf opens the object.
            "opt", "-passes=internalize,ipsccp<func-spec>,globaldce,verify",
            "-internalize-public-api-list=" + public_api,
            folder / ("irq.bc" if irq_pairs else "abi.bc"), "-o",
            folder / "callbacks.bc"], {}))
    if entry_inline_target:
        source = folder / ("callbacks.bc" if active_callbacks else
                           "irq.bc" if irq_pairs else "abi.bc")
        stages.insert(-1, ("entry_inline", [
            "opt", "-load-pass-plugin=" + str(plugins["inline"]),
            "-passes=p-entry-inline,always-inline,verify", source,
            "-o", folder / "inline.bc"],
            {"P_ROOT_TARGET": row["function"]}))
    if optimize_entry:
        source = folder / ("inline.bc" if entry_inline_target else
                           "callbacks.bc" if active_callbacks else
                           "irq.bc" if irq_pairs else "abi.bc")
        public_api = "f_probe_entry,f_probe_fent,f_probe_license,ebpfos_component_arena,i_native_calls"
        if checked_output_root:
            public_api += ",p_entry_root"
        stages.insert(-1, ("entry_optimize", [
            "opt", "-passes=default<O2>" +
            (",internalize,globaldce" if prune_dead_entry else "") + ",verify",
            *(["-internalize-public-api-list=" + public_api]
              if prune_dead_entry else []), source,
            "-o", folder / "optimized.bc"], {}))
    if "context" in plugins:
        position = next(i for i, (stage, _, _) in enumerate(stages) if stage == "arena_link")
        stages.insert(position, ("entry_context", [
            "opt", "-load-pass-plugin=" + str(plugins["context"]),
            "-passes=u-entry-context,verify", folder / "u.bc", "-o",
            folder / "context.bc"], {}))
    if checked_output_root:
        root_env = {"P_ROOT_TARGET": row["function"],
                    "P_ROOT_ARG_INDEX": checked_root_mode,
                    "P_ROOT_BYTES": str(checked_output_root),
                    "P_ROOT_ENTRIES": str(checked_root_entries),
                    "P_ROOT_INTERNALIZE_TARGET": "1",
                    "P_ROOT_POINTER_FIELDS": "1" if entry_pointer_fields or entry_pointer_graph or entry_graph_arguments else "0",
                    "P_ROOT_POINTER_GRAPH": "1" if entry_pointer_graph or entry_graph_arguments else "0",
                    "P_ROOT_GRAPH_ARGUMENTS": "1" if entry_graph_arguments else "0"}
        stages.insert(1, ("root_link", ["llvm-link", folder / "entry.bc",
                                         plugins["root_map"], "-o",
                                         folder / "root-linked.bc"], {}))
        if root_after_lowering:
            stages.insert(2, ("root_bind", [
                "opt", "-load-pass-plugin=" + str(plugins["root"]),
                "-passes=p-entry-root,verify", folder / "root-linked.bc",
                "-o", folder / "root-bound.bc"],
                dict(root_env, P_ROOT_POINTER_FIELDS="0", P_ROOT_POINTER_GRAPH="0",
                     P_ROOT_GRAPH_ARGUMENTS="0")))
        stages.insert(4 if root_after_lowering else 2, ("root", [
            "opt", "-load-pass-plugin=" + str(plugins["root"]),
            "-passes=p-entry-root,verify",
            folder / ("p.bc" if root_after_lowering else "root-linked.bc"),
            "-o", folder / "root.bc"], root_env))
    if machine_imports:
        stages.insert(3 if checked_output_root else 1, ("u_machine", [
            "opt", "-load-pass-plugin=" + str(plugins["machine"]),
            "-passes=u-machine-imports,verify",
            folder / ("root-bound.bc" if checked_output_root and root_after_lowering else
                      "root.bc" if checked_output_root else "entry.bc"),
            "-o", folder / "machine.bc"], {}))
    if prune_dead_data:
        position = next(i for i, item in enumerate(stages) if item[0] == "u_bound")
        stages.insert(position, ("prune_unit", [
            "opt", "-load-pass-plugin=" + str(plugins["prune"]),
            "-passes=ebpfos-prune-unit,globaldce,verify", folder /
            ("root.bc" if checked_output_root and root_after_lowering else "p.bc"),
            "-o", folder / "pruned.bc"], {}))
    if "sections" in plugins:
        if machine_imports:
            machine_position = next(i for i, item in enumerate(stages)
                                    if item[0] == "u_machine")
            machine_argv = stages[machine_position][1]
            early_input = machine_argv[-3]
            machine_argv[-3] = folder / "sections-early.bc"
            stages.insert(machine_position, ("u_sections_early", [
                "opt", "-load-pass-plugin=" + str(plugins["sections"]),
                "-passes=u-section-conventions,verify", early_input,
                "-o", folder / "sections-early.bc"], {"U_SECTION_EARLY": "1"}))
        position = next(i for i, item in enumerate(stages) if item[0] == "p_lower")
        source = folder / ("machine.bc" if machine_imports else
                           "root-bound.bc" if checked_output_root and root_after_lowering else
                           "root.bc" if checked_output_root else "entry.bc")
        stages.insert(position, ("u_sections", [
            "opt", "-load-pass-plugin=" + str(plugins["sections"]),
            "-passes=u-section-conventions,verify", source,
            "-o", folder / "sections.bc"],
            ({"U_SECTION_FEATURES": str(plugins["section_features"])}
             if "section_features" in plugins else {})))
    result = dict(row, bpf_codegen="fail", guest_load="not_run",
                  verified="not_run", native_calls="0", first_failure="",
                  koperation_classes="", evidence=str(folder))
    for stage, argv, extra in stages:
        if stage == "u_sections_early":
            decoded = subprocess.run(["llvm-dis", "-o", "-", str(argv[-3])],
                                     capture_output=True)
            if decoded.returncode == 0 and b"__ex_table" not in decoded.stdout:
                machine_stage = next(item for item in stages if item[0] == "u_machine")
                machine_stage[1][-3] = argv[-3]
                continue
        log = folder / (stage + ".log")
        rc = codegen_command(argv, log, plugins.get("stackframes"),
                             {**os.environ, **extra}, timeout=90)
        if stage == "arena_abi" and "indirect" in plugins:
            native = 0
            for line in log.read_text(errors="replace").splitlines():
                parts = line.split("\t")
                if len(parts) == 4 and parts[0] == "indirect_target" and \
                        parts[3] == "native_import":
                    native += 1
            result["native_calls"] = str(native)
        if stage == "u_sections_early" and not rc and \
                "U_SECTION_EX_LOWERED=0" in log.read_text():
            # Use the original input when no exception entry was lowered.
            # A no-op opt round trip can perturb BPF backend ordering.
            machine_stage = next(item for item in stages if item[0] == "u_machine")
            machine_stage[1][-3] = argv[-3]
        if stage == "entry_context" and not rc and not log.stat().st_size:
            # No caller effect was added. Keep the original module as the
            # link input, including its source filename and metadata.
            for next_stage, next_argv, _ in stages:
                if next_stage == "arena_link":
                    next_argv[1] = folder / "u.bc"
                    break
        if stage == "codegen" and rc and "Not supported instr: <MCInst 26>" in \
                log.read_text(errors="replace"):
            assembly = folder / "codegen.s"
            rc = codegen_command(["llc", "-mtriple=bpf", "-mcpu=v3",
                          "-filetype=asm",
                          folder / ("optimized.bc" if optimize_entry else
                                    "inline.bc" if entry_inline_target else
                                    "callbacks.bc" if active_callbacks else
                                    "irq.bc" if irq_pairs else "abi.bc"),
                          "-o", assembly],
                         folder / "codegen-asm.log", plugins.get("stackframes"), timeout=90)
            if not rc:
                count = canonicalize_bpf_assembly(assembly)
                if count:
                    with (folder / "codegen-asm.log").open("a") as output:
                        output.write(f"canonicalized_mov32={count}\n")
                rc = command(["llvm-mc", "-triple=bpf", "-mcpu=v3",
                              "-filetype=obj", assembly, "-o",
                              base / "objects" / (ident + ".o")],
                             folder / "codegen-mc.log", timeout=90)
        if stage == "codegen" and rc and optimize_entry:
            # LLVM's BPF backend can reject optimized IR that it accepted
            # before cleanup. Keep the original lowered module as a compiler
            # fallback; both variants still face the same stock verifier.
            original = folder / ("inline.bc" if entry_inline_target else
                                 "callbacks.bc" if active_callbacks else
                                 "irq.bc" if irq_pairs else "abi.bc")
            rc = codegen_command(["llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
                          original, "-o", base / "objects" / (ident + ".o")],
                         folder / "codegen-unoptimized.log", plugins.get("stackframes"), timeout=90)
            if rc and "Not supported instr: <MCInst 26>" in \
                    (folder / "codegen-unoptimized.log").read_text(errors="replace"):
                assembly = folder / "codegen-unoptimized.s"
                rc = codegen_command(["llc", "-mtriple=bpf", "-mcpu=v3",
                              "-filetype=asm", original, "-o", assembly],
                             folder / "codegen-unoptimized-asm.log", plugins.get("stackframes"), timeout=90)
                if not rc:
                    count = canonicalize_bpf_assembly(assembly)
                    if count:
                        with (folder / "codegen-unoptimized-asm.log").open("a") as output:
                            output.write(f"canonicalized_mov32={count}\n")
                    rc = command(["llvm-mc", "-triple=bpf", "-mcpu=v3",
                                  "-filetype=obj", assembly, "-o",
                                  base / "objects" / (ident + ".o")],
                                 folder / "codegen-unoptimized-mc.log", timeout=90)
        if stage == "codegen" and rc:
            backend_logs = [log, folder / "codegen-asm.log",
                            folder / "codegen-unoptimized.log",
                            folder / "codegen-unoptimized-asm.log"]
            backend_text = "\n".join(path.read_text(errors="replace")
                                     for path in backend_logs if path.exists())
            has_cttz = "unimplemented opcode: 191" in backend_text
            has_memset = "built-in function 'memset' is not supported" in backend_text
            obj = base / "objects" / (ident + ".o")
            if has_cttz and lower_cttz and "cttz" in plugins:
                rc = retry_lowered_codegen(
                    argv[-3], obj, [plugins["cttz"]],
                    ["ebpfos-lower-cttz"], "cttz", folder, plugins.get("stackframes"))
                cttz_log = folder / "codegen-cttz.log"
                if rc and cttz_log.exists():
                    has_memset |= "built-in function 'memset' is not supported" in \
                        cttz_log.read_text(errors="replace")
            if rc and has_memset and lower_dynamic_memset and "memset" in plugins:
                transforms = ["ebpfos-lower-dynamic-memset"]
                dependencies = [plugins["memset"]]
                if has_cttz and lower_cttz and "cttz" in plugins:
                    transforms.insert(0, "ebpfos-lower-cttz")
                    dependencies.insert(0, plugins["cttz"])
                rc = retry_lowered_codegen(
                    argv[-3], obj, dependencies, transforms, "memset", folder, plugins.get("stackframes"))
        if rc:
            details = log.read_text(errors="replace")
            if stage == "codegen":
                for suffix in ("codegen-asm.log", "codegen-mc.log",
                               "codegen-unoptimized.log",
                               "codegen-unoptimized-asm.log",
                               "codegen-unoptimized-mc.log", "cttz.log",
                               "codegen-cttz.log", "codegen-cttz-asm.log",
                               "codegen-cttz-mc.log", "memset.log",
                               "codegen-memset.log", "codegen-memset-asm.log",
                               "codegen-memset-mc.log"):
                    extra_log = folder / suffix
                    if extra_log.exists():
                        details += extra_log.read_text(errors="replace")
            result["first_failure"] = failure(stage, details)
            break
    else:
        obj = base / "objects" / (ident + ".o")
        if obj.exists() and obj.read_bytes()[:4] == b"\x7fELF":
            revised = folder / "map-exports.o"
            rc = command(["python3", ROOT / "tools/componentizer/whole_kernel/normalize_map_exports.py",
                          obj, revised], folder / "map-exports.log")
            if rc:
                result["first_failure"] = "map_export_normalize_failed"
            else:
                revised.replace(obj)
            if normalize_btf_lines and not result["first_failure"]:
                revised = folder / "normalized.o"
                rc = command(["python3", ROOT / "tools/componentizer/whole_kernel/normalize_btf_ext.py",
                              obj, revised], folder / "btf-lines.log")
                if rc:
                    result["first_failure"] = "btf_line_normalize_failed"
                else:
                    revised.replace(obj)
            if not result["first_failure"]:
                if entry_mode == "dual" and b"fentry/" not in obj.read_bytes():
                    # A stale F or prune pass can silently drop the retry entry.
                    result["first_failure"] = "dual_entry_missing"
                else:
                    result["bpf_codegen"] = "pass"
                    nm = subprocess.run(["llvm-nm", "-u", str(obj)], text=True,
                                        capture_output=True)
                    (folder / "undefined.txt").write_text(nm.stdout + nm.stderr)
        else:
            result["first_failure"] = "missing_bpf_elf"
    # Keep raw diagnostics and emitted object; regenerated IR is disposable.
    for path in folder.glob("*.bc"):
        path.unlink()
    if (checked_output_root and root_after_lowering and stage == "codegen" and
            result["bpf_codegen"] != "pass"):
        # A later binding can prevent O2 from removing unsupported source
        # assembly. Retry the established ordering, preserving this attempt.
        attempt = folder / "lowered-root-attempt"
        attempt.mkdir(exist_ok=True)
        for path in folder.iterdir():
            if path.is_file():
                path.replace(attempt / path.name)
        retried = compile_unit(
            row, base, plugins, bound_pairs, p_table, runtime,
            kop_env, normalize_btf_lines=normalize_btf_lines,
            prune_dead_data=prune_dead_data, pack_defined_abi=pack_defined_abi,
            pack_defined_return=pack_defined_return,
            lower_wide_mul_compare=lower_wide_mul_compare,
            machine_imports=machine_imports, irq_pairs=irq_pairs,
            checked_output_root=checked_output_root,
            constant_callbacks=constant_callbacks,
            checked_root_mode=checked_root_mode,
            checked_root_entries=checked_root_entries, entry_mode=entry_mode,
            entry_pointer_fields=entry_pointer_fields,
            entry_pointer_graph=entry_pointer_graph,
            entry_graph_arguments=entry_graph_arguments,
            entry_inline_target=entry_inline_target,
            optimize_entry=optimize_entry, prune_dead_entry=prune_dead_entry,
            lower_cttz=lower_cttz, lower_dynamic_memset=lower_dynamic_memset,
            root_after_lowering=False)
        retried["evidence"] += ";" + str(attempt)
        return retried
    return result


def guest_results(log):
    cases = {}
    current = None
    for line in log.splitlines():
        begin = re.search(r"F_CASE_BEGIN (\d+)__unit__closure", line)
        obj = re.search(r"(?:^OBJECT |^libbpf: (?:loading object from|license of) )"
                        r"/objects/(\d+)__unit__closure\.o", line)
        if begin:
            current = begin.group(1)
            cases[current] = []
        elif obj and obj.group(1) != current:
            # Kernel printk can split BEGIN, OBJECT and loading-object lines.
            # The later libbpf license line can still recover the case boundary.
            current = obj.group(1)
            cases[current] = []
        elif current:
            cases[current].append(line)
            if "F_CASE_END " in line:
                current = None
    return {key: "\n".join(lines) for key, lines in cases.items()}


def guest_admitted(ident, detail):
    # Boot clocksource printk can interrupt a successful PROGRAM record even
    # inside PASS. Rejoin that status record only; keep verifier text raw.
    status = detail
    begin = detail.find("PROGRAM ")
    end = detail.find("LOAD_RESULT", begin) if begin >= 0 else -1
    if end >= 0:
        status = re.sub(r"(?:tsc:|clocksource:)[^\n]*\n", "", detail[begin:end])
    return bool("LOAD_RESULT 0" in detail and
                re.search(r"PROGRAM \S+ PASS fd=\d+", status) and
                re.search(r"F_CASE_RC " + re.escape(ident) +
                          r"__unit__closure 0(?=\n|$|tsc:|clocksource:)", detail))


def guest_failure(detail):
    if re.search(r"F_CASE_RC \S+ (?:124|137)(?:\n|$)", detail):
        return "verifier_timeout"
    if "VERIFIER_LOG_BEGIN" in detail:
        verifier = detail.split("VERIFIER_LOG_BEGIN", 1)[1].split(
            "VERIFIER_LOG_END", 1)[0]
    else:
        verifier = ""
    patterns = (
        ("missing_program_type", r"program type.*not specified|failed to guess program type"),
        ("verifier_line_info", r"Invalid line_info|Invalid insn code at line_info|missing bpf_line_info"),
        ("verifier_func_info", r"func_info BTF section doesn't match subprog layout"),
        ("verifier_invalid_access", r"invalid mem access|invalid access to map value|invalid indirect read"),
        ("verifier_pointer_type", r"reference type.*cannot be determined|R\d+ type=.*expected|pointer type"),
        ("verifier_stack", r"stack depth|stack limit|stack size"),
        ("verifier_reference", r"Unreleased reference|reference leak"),
        ("verifier_complexity", r"too many instructions|complexity limit|program is too large"),
        ("verifier_unknown_call", r"unknown func|unknown helper|invalid func"),
        ("verifier_unknown_opcode", r"unknown opcode|invalid BPF instruction"),
    )
    for name, pattern in patterns:
        if re.search(pattern, verifier, re.I):
            return name
    if re.search(r"failed to find (?:kernel )?BTF|extern.*BTF|BTF type ID.*not found",
                 detail, re.I):
        return "unresolved_external_btf"
    if "OPEN_FAIL" in detail:
        return "libbpf_open_failed"
    if verifier.strip():
        return "verifier_reject"
    return "libbpf_load_failed"


def load_batch(rows, out, image, number, case_timeout, libbpf_static,
               entry_mode):
    folder = out / "guests" / str(number)
    folder.mkdir(parents=True, exist_ok=True)
    cases = [{"unit": row["id"], "function": "unit", "mode": "closure",
              "object": str(out / "objects" / (row["id"] + ".o"))}
             for row in rows]
    (folder / "cases.json").write_text(json.dumps(cases) + "\n")
    env = {**os.environ,
           "F_USE_L1": "1" if entry_mode in ("syscall", "dual") else "0",
           **({"F_DUAL_ENTRY": "1"} if entry_mode == "dual" else {}),
           "F_LIBBPF_STATIC": str(libbpf_static)}
    if case_timeout:
        env["F_CASE_TIMEOUT"] = str(case_timeout)
    rc = command(["sh", ROOT / "experiments/f-per-function/run-kvm.sh",
                  folder, image], folder / "kvm-driver.log", env, timeout=1200)
    raw = (folder / "guest.log").read_text(errors="replace") if (
        folder / "guest.log").exists() else ""
    parsed = guest_results(raw)
    for row in rows:
        detail = parsed.get(row["id"], "")
        row["evidence"] += ";" + str(folder / "guest.log")
        if not detail:
            row["guest_load"] = "fail"
            row["verified"] = "fail"
            row["first_failure"] = "guest_case_missing" if rc == 0 else "guest_run_failed"
        elif guest_admitted(row["id"], detail):
            row["guest_load"] = "pass"
            row["verified"] = "pass"
        else:
            row["guest_load"] = "fail"
            row["verified"] = "fail"
            row["first_failure"] = guest_failure(detail)


def save_coverage(rows, out):
    path = out / "coverage.tsv"
    temporary = out / "coverage.tsv.tmp"
    with temporary.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda row: int(row["id"])))
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ir", type=Path, required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--link-unit", required=True)
    parser.add_argument("--bound-pairs", type=Path, required=True)
    parser.add_argument("--p-table", type=Path, default=ROOT /
                        "experiments/p-planner/x86-asm-table-round7.tsv")
    parser.add_argument("--section-plugin", type=Path,
                        help="LLVM section-convention pass to run before P lowering")
    parser.add_argument("--section-conventions", action="store_true",
                        help="build and run the pinned section-convention pass")
    parser.add_argument("--section-features", type=Path,
                        help="guest CPU feature bits for alternative selection")
    parser.add_argument("--p-plugin", type=Path,
                        help="use a locally built P plugin for a paired trial")
    parser.add_argument("--kop-ids", type=Path,
                        help="matching guest image KOperation BTF IDs, two-column TSV")
    parser.add_argument("--normalize-btf-lines", action="store_true",
                        help="deduplicate same-instruction BTF line records")
    prune = parser.add_mutually_exclusive_group()
    prune.add_argument("--prune-dead-data", dest="prune_dead_data",
                       action="store_true",
                       help="drop native definitions unreachable after P lowering (default)")
    prune.add_argument("--no-prune-dead-data", dest="prune_dead_data",
                       action="store_false",
                       help="retain unreachable native definitions for a control run")
    parser.set_defaults(prune_dead_data=True)
    parser.add_argument("--pack-defined-abi", action="store_true",
                        help="pack direct calls to defined functions with over five arguments")
    parser.add_argument("--pack-defined-return", action="store_true",
                        help="move direct-only aggregate returns into caller-owned storage")
    parser.add_argument("--lower-wide-mul-compare", action="store_true",
                        help="lower signed 64x64-to-128 comparison arithmetic")
    parser.add_argument("--machine-imports", action="store_true",
                        help="lower recognized x86 machine imports before P retargeting")
    parser.add_argument("--irq-pairs", action="store_true",
                        help="lower paired irqsave/restore through stock flag slots")
    parser.add_argument("--entry-context", action="store_true",
                        help="supply inferred caller preemption context to synthetic entries")
    parser.add_argument("--entry-context-revision",
                        help="committed caller-context pass revision; defaults to --pass-revision")
    parser.add_argument("--constant-callbacks", action="store_true",
                        help="copy constant callback bodies and specialize internal calls")
    parser.add_argument("--checked-output-root", "--checked-root-bytes",
                        dest="checked_output_root", type=int, default=4096,
                        help="bytes per bounded synthetic entry value; 0 disables binding")
    parser.add_argument("--checked-root-mode",
                        choices=("first-output", "first-input", "first-bounded",
                                 "all-bounded"),
                        default="all-bounded",
                        help="select a bounded output or direct-read input argument")
    parser.add_argument("--checked-root-entries", type=int, default=16,
                        help="number of independent checked map values")
    parser.add_argument("--root-after-lowering", action=argparse.BooleanOptionalAction,
                        default=False,
                        help="bind basic roots early, then discover pointer graphs after x86 memory lowering")
    parser.add_argument("--entry-pointer-fields", action="store_true",
                        help="supply shallow pointer fields in checked diagnostic stack roots")
    parser.add_argument("--entry-pointer-graph", action="store_true",
                        help="infer nested diagnostic pointer fields through direct compiled calls")
    parser.add_argument("--entry-graph-arguments", action="store_true",
                        help="also bind required arguments with finite diagnostic graphs; implies pointer graph")
    parser.add_argument("--entry-inline-target", action="store_true",
                        help="inline the selected source body into its checked diagnostic entry")
    parser.add_argument("--optimize-entry", action=argparse.BooleanOptionalAction,
                        default=None,
                        help="run standard LLVM O2 cleanup after entry inlining (default with --entry-inline-target)")
    parser.add_argument("--dead-stackframes", action=argparse.BooleanOptionalAction,
                        default=True,
                        help="lower redundant stack snapshots before every BPF backend attempt (default)")
    parser.add_argument("--dead-stackframes-plugin", type=Path,
                        help="locally built dead-stackframe pass for a paired trial")
    parser.add_argument("--dead-stackframes-revision",
                        help="committed final stack lowering revision; defaults to HEAD")
    parser.add_argument("--prune-dead-entry", action="store_true",
                        help="internalize and remove unreachable entry definitions after O2; use only for unresolved external BTF retries")
    parser.add_argument("--lower-cttz", action=argparse.BooleanOptionalAction,
                        default=True,
                        help="retry LLVM's unsupported trailing-zero count with ordinary BPF v3 integer operations")
    parser.add_argument("--cttz-revision",
                        help="committed trailing-zero pass revision; defaults to HEAD")
    parser.add_argument("--lower-dynamic-memset", action=argparse.BooleanOptionalAction,
                        default=True,
                        help="retry unsupported variable-length memset as an equivalent byte loop")
    parser.add_argument("--memset-revision",
                        help="committed dynamic-memset pass revision; defaults to HEAD")
    parser.add_argument("--checked-output-root-revision",
                        help="committed checked output root pass revision")
    parser.add_argument("--pass-revision", help="one committed F/P/U/arena revision for all link units")
    parser.add_argument("--f-revision", help="committed F entry pass revision; defaults to HEAD in dual mode, otherwise --pass-revision")
    parser.add_argument("--prune-revision", help="committed prune pass revision; defaults to HEAD in dual mode, otherwise --pass-revision")
    parser.add_argument("--abi-revision", help="committed arena ABI pass revision; defaults to --pass-revision")
    parser.add_argument("--entry-mode", choices=("syscall", "fentry", "dual"),
                        default="syscall",
                        help="probe entry ABI: syscall, BTF fentry, or syscall then typed fentry retry")
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--count", type=int, default=0,
                        help="zero means all remaining functions")
    parser.add_argument("--function-file", type=Path,
                        help="one exact defined function name per line")
    parser.add_argument("--native-addresses", type=Path,
                        help="unique symbol/address pairs from the matching non-relocatable guest image")
    parser.add_argument("--cut-native-callees", action="store_true",
                        help="import direct callees with matching-image addresses and BTF")
    parser.add_argument("--wide-abi-fallback", action="store_true",
                        help="retry wide native imports with their available source bodies")
    parser.add_argument("--indirect-plugin", type=Path,
                        help="locally built typed import dispatcher for a paired cut trial")
    parser.add_argument("--splitter", type=Path,
                        help="locally built splitter for a paired cut trial")
    parser.add_argument("--component-exports", type=Path,
                        help="native symbol to callable compiled-export bindings")
    parser.add_argument("--provider-coverage", type=Path,
                        help="prior same-image coverage whose admitted functions are linked as providers")
    parser.add_argument("--provider-targets", type=Path,
                        help="per-root admitted provider targets (id, callee TSV)")
    parser.add_argument("--denied-native-imports", type=Path,
                        help="stock-verifier denied native callees whose preflight-clear source bodies are retained")
    parser.add_argument("--denied-native-targets", type=Path,
                        help="per-root denied native callees whose source bodies are retained")
    parser.add_argument("--native-authority-report", type=Path,
                        help="C++ cut authority report for source-backed native import resolution")
    parser.add_argument("--chunk", type=int, default=500,
                        help="completed function rows per checkpoint")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--guest-batch", type=int, default=200)
    parser.add_argument("--case-timeout", type=int, default=60,
                        help="seconds per guest load; zero disables the watchdog")
    parser.add_argument("--compile-only", action="store_true")
    parser.add_argument("--preflight", action="store_true",
                        help="propagate unmapped P operation stops through direct calls")
    parser.add_argument("--resume", action="store_true",
                        help="continue completed compilation and guest batches")
    parser.add_argument("--retry-incomplete", action="store_true",
                        help="on resume, retry cases from a failed guest batch")
    args = parser.parse_args()
    if args.cut_native_callees and not args.native_addresses:
        parser.error("--cut-native-callees requires --native-addresses")
    if args.cut_native_callees and not (args.pack_defined_abi and args.pack_defined_return):
        parser.error("--cut-native-callees requires packed defined-call arguments and returns")
    if args.wide_abi_fallback and not args.cut_native_callees:
        parser.error("--wide-abi-fallback requires --cut-native-callees")
    if args.provider_targets and not args.provider_coverage:
        parser.error("--provider-targets requires --provider-coverage")
    if args.denied_native_imports and args.denied_native_targets:
        parser.error("use either global or per-root denied native imports")
    if args.native_authority_report and (args.denied_native_imports or args.denied_native_targets):
        parser.error("native authority report conflicts with explicit denied native imports")
    if (args.indirect_plugin or args.component_exports or args.provider_coverage or
            args.provider_targets or args.denied_native_imports or
            args.denied_native_targets or args.native_authority_report) and \
            not args.cut_native_callees:
        parser.error("dispatch and provider options require --cut-native-callees")
    if args.section_features:
        if not (args.section_conventions or args.section_plugin):
            parser.error("--section-features needs a section-convention pass")
        feature_lines = args.section_features.read_text().splitlines()
        identity = next((line.removeprefix("# image_sha256=") for line in feature_lines
                         if line.startswith("# image_sha256=")), None)
        if identity != hashlib.sha256(args.image.read_bytes()).hexdigest():
            parser.error("section CPU features do not match the guest image")
    if args.optimize_entry is None:
        args.optimize_entry = args.entry_inline_target
    if args.prune_dead_entry and not args.optimize_entry:
        parser.error("--prune-dead-entry requires --optimize-entry")
    if args.checked_output_root < 0 or args.checked_output_root > 4096:
        parser.error("--checked-output-root must be between 0 and 4096")
    if not 1 <= args.checked_root_entries <= 16:
        parser.error("--checked-root-entries must be between 1 and 16")
    if args.checked_root_mode == "all-bounded" and args.checked_root_entries < 2:
        parser.error("all-bounded needs at least two root entries")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "objects").mkdir(exist_ok=True)
    if args.kop_ids:
        expected = subprocess.check_output(
            ["sh", str(ROOT / "tools/componentizer/plan/koperation_image_ids.sh"),
             str(args.image.resolve())], cwd=ROOT, text=True,
            stderr=subprocess.DEVNULL)
        image_ids = dict(csv.reader(expected.splitlines(), delimiter="\t"))
        with args.kop_ids.open() as stream:
            supplied_ids = dict(csv.reader(stream, delimiter="\t"))
        stale = {name: (value, image_ids.get(name))
                 for name, value in supplied_ids.items()
                 if image_ids.get(name) != value}
        if stale:
            raise ValueError(f"KOperation IDs do not match --image: {stale}")
    revision = subprocess.check_output(
        ["git", "rev-parse", args.pass_revision or "HEAD"], cwd=ROOT,
        text=True).strip()
    f_revision = subprocess.check_output(
        ["git", "rev-parse", args.f_revision or
         ("HEAD" if args.entry_mode == "dual" else revision)], cwd=ROOT,
        text=True).strip()
    prune_revision = None
    if args.prune_dead_data:
        prune_revision = subprocess.check_output(
            ["git", "rev-parse", args.prune_revision or
             ("HEAD" if args.entry_mode == "dual" else revision)], cwd=ROOT,
            text=True).strip()
    abi_revision = subprocess.check_output(
        ["git", "rev-parse", args.abi_revision or revision], cwd=ROOT,
        text=True).strip()
    context_revision = None
    if args.entry_context:
        context_revision = subprocess.check_output(
            ["git", "rev-parse", args.entry_context_revision or revision],
            cwd=ROOT, text=True).strip()
    root_revision = None
    if args.checked_output_root:
        root_revision = subprocess.check_output(
            ["git", "rev-parse", args.checked_output_root_revision or revision],
            cwd=ROOT, text=True).strip()
    cttz_revision = None
    if args.lower_cttz:
        cttz_revision = subprocess.check_output(
            ["git", "rev-parse", args.cttz_revision or "HEAD"],
            cwd=ROOT, text=True).strip()
    memset_revision = None
    if args.lower_dynamic_memset:
        memset_revision = subprocess.check_output(
            ["git", "rev-parse", args.memset_revision or "HEAD"],
            cwd=ROOT, text=True).strip()
    inputs = {
        "revision": revision, "f_revision": f_revision,
        "prune_revision": prune_revision,
        "abi_revision": abi_revision,
        "ir": str(args.ir.resolve()),
        "image": str(args.image.resolve()), "link_unit": args.link_unit,
        "native_addresses": str(args.native_addresses.resolve()) if args.native_addresses else None,
        "cut_native_callees": args.cut_native_callees,
        "wide_abi_fallback": args.wide_abi_fallback,
        "component_exports": str(args.component_exports.resolve()) if args.component_exports else None,
        "provider_coverage_sha256": (hashlib.sha256(args.provider_coverage.read_bytes()).hexdigest()
                                     if args.provider_coverage else None),
        "provider_targets_sha256": (hashlib.sha256(args.provider_targets.read_bytes()).hexdigest()
                                    if args.provider_targets else None),
        "denied_native_imports_sha256": (
            hashlib.sha256(args.denied_native_imports.read_bytes()).hexdigest()
            if args.denied_native_imports else None),
        "denied_native_targets_sha256": (
            hashlib.sha256(args.denied_native_targets.read_bytes()).hexdigest()
            if args.denied_native_targets else None),
        "native_authority_report_sha256": (
            hashlib.sha256(args.native_authority_report.read_bytes()).hexdigest()
            if args.native_authority_report else None),
        "section_conventions": args.section_conventions,
        "section_features_sha256": (hashlib.sha256(args.section_features.read_bytes()).hexdigest()
                                    if args.section_features else None),
        "case_timeout": args.case_timeout,
        "clang": subprocess.check_output(["clang", "--version"], text=True).splitlines()[0],
        "llc": subprocess.check_output(["llc", "--version"], text=True).splitlines()[0],
        "kop_ids_sha256": (hashlib.sha256(args.kop_ids.read_bytes()).hexdigest()
                           if args.kop_ids else None),
        "normalize_btf_lines": args.normalize_btf_lines,
        "prune_dead_data": args.prune_dead_data,
        "pack_defined_abi": args.pack_defined_abi,
        "pack_defined_return": args.pack_defined_return,
        "lower_wide_mul_compare": args.lower_wide_mul_compare,
        "machine_imports": args.machine_imports,
        "irq_pairs": args.irq_pairs,
        "entry_context": args.entry_context,
        "entry_context_revision": context_revision,
        "constant_callbacks": args.constant_callbacks,
        "checked_output_root": args.checked_output_root,
        "root_after_lowering": args.root_after_lowering,
        "checked_root_mode": args.checked_root_mode,
        "checked_root_entries": args.checked_root_entries,
        "entry_pointer_fields": args.entry_pointer_fields,
        "entry_pointer_graph": args.entry_pointer_graph,
        "entry_graph_arguments": args.entry_graph_arguments,
        "entry_inline_target": args.entry_inline_target,
        "optimize_entry": args.optimize_entry,
        "dead_stackframes": args.dead_stackframes,
        "prune_dead_entry": args.prune_dead_entry,
        "lower_cttz": args.lower_cttz,
        "cttz_revision": cttz_revision,
        "lower_dynamic_memset": args.lower_dynamic_memset,
        "memset_revision": memset_revision,
        "checked_output_root_revision": root_revision,
        "global_data_probe": args.entry_mode,
    }
    input_path = out / "inputs.json"
    if args.resume and input_path.exists():
        previous = json.loads(input_path.read_text())
        previous.setdefault("section_conventions", False)
        previous.setdefault("native_addresses", None)
        previous.setdefault("cut_native_callees", False)
        previous.setdefault("wide_abi_fallback", False)
        previous.setdefault("component_exports", None)
        previous.setdefault("provider_coverage_sha256", None)
        previous.setdefault("provider_targets_sha256", None)
        previous.setdefault("denied_native_imports_sha256", None)
        previous.setdefault("denied_native_targets_sha256", None)
        previous.setdefault("native_authority_report_sha256", None)
        previous.setdefault("section_features_sha256", None)
        previous.setdefault("root_after_lowering", False)
        previous.setdefault("entry_context", False)
        previous.setdefault("entry_pointer_fields", False)
        previous.setdefault("entry_pointer_graph", False)
        previous.setdefault("entry_graph_arguments", False)
        previous.setdefault("entry_inline_target", False)
        previous.setdefault("optimize_entry", False)
        previous.setdefault("dead_stackframes", False)
        previous.setdefault("prune_dead_entry", False)
        previous.setdefault("abi_revision", previous["revision"])
        previous.setdefault("prune_revision", previous["revision"] if
                            previous["prune_dead_data"] else None)
        previous.setdefault("lower_cttz", False)
        previous.setdefault("cttz_revision", None)
        previous.setdefault("lower_dynamic_memset", False)
        previous.setdefault("memset_revision", None)
        if any(previous.get(name) != inputs[name] for name in
               ("revision", "f_revision", "prune_revision", "abi_revision", "ir", "image", "link_unit", "native_addresses", "cut_native_callees", "wide_abi_fallback", "component_exports", "provider_coverage_sha256", "provider_targets_sha256", "denied_native_imports_sha256", "denied_native_targets_sha256", "native_authority_report_sha256", "kop_ids_sha256",
                "normalize_btf_lines", "prune_dead_data", "pack_defined_abi",
                "pack_defined_return", "lower_wide_mul_compare",
                "machine_imports", "irq_pairs", "entry_context", "entry_context_revision", "checked_output_root",
                "section_conventions", "section_features_sha256",
                "checked_output_root_revision", "root_after_lowering", "checked_root_mode",
                "constant_callbacks", "checked_root_entries", "entry_pointer_fields",
                "entry_pointer_graph",
                "entry_graph_arguments",
                "entry_inline_target",
                "optimize_entry",
                "dead_stackframes",
                "prune_dead_entry",
                "lower_cttz", "cttz_revision",
                "lower_dynamic_memset", "memset_revision",
                "global_data_probe")):
            raise ValueError("resume inputs differ from the saved run")
    input_path.write_text(json.dumps(inputs, indent=2) + "\n")
    splitter = out / "split"
    if args.splitter:
        splitter = args.splitter.resolve()
    else:
        snapshot_splitter(revision, splitter, out / "split-build.log")
    native_btf = matching_btf_functions(args.image.resolve(), out) if args.cut_native_callees else None
    inventory = out / "inventory"
    if command([splitter, "--input", args.ir.resolve(), "--out", inventory,
                *(["--native-addresses", args.native_addresses.resolve()]
                  if args.native_addresses else []),
                *(["--cut-native-callees", "--native-btf-functions", native_btf]
                  if native_btf else []),
                *(["--wide-abi-fallback"] if args.wide_abi_fallback else []),
                *(["--provider-coverage", args.provider_coverage.resolve()]
                  if args.provider_coverage else []),
                *(["--provider-targets", args.provider_targets.resolve()]
                  if args.provider_targets else []),
                *(["--denied-native-imports", args.denied_native_imports.resolve()]
                  if args.denied_native_imports else []),
                *(["--denied-native-targets", args.denied_native_targets.resolve()]
                  if args.denied_native_targets else []),
                *(["--native-authority-report", args.native_authority_report.resolve()]
                  if args.native_authority_report else []),
                *(["--constant-callbacks"] if args.constant_callbacks else [])],
               out / "inventory.log", timeout=600):
        raise RuntimeError("whole IR inventory failed")
    all_rows = list(csv.DictReader((inventory / "functions.tsv").open(),
                                   delimiter="\t"))
    end = min(len(all_rows), args.start + args.count) if args.count else len(all_rows)
    chosen = set(range(args.start, end))
    if args.function_file:
        requested = {line.strip() for line in args.function_file.read_text().splitlines()
                     if line.strip()}
        by_name = {}
        for row in all_rows:
            by_name.setdefault(row["function"], []).append(int(row["id"]))
        missing = sorted(name for name in requested if len(by_name.get(name, ())) != 1)
        if missing:
            raise ValueError(f"function names missing or ambiguous in linked IR: {missing[:10]}")
        chosen &= {by_name[name][0] for name in requested}
        if len(chosen) != len(requested):
            raise ValueError("function-file names fall outside --start/--count")
    plugins = {key: out / (key + ".so") for key in ("f", "p", "u", "abi")}
    if args.section_plugin:
        plugins["sections"] = args.section_plugin.resolve()
    elif args.section_conventions:
        plugins["sections"] = out / "sections.so"
        snapshot_plugin(revision, "tools/componentizer/sections/pass.cpp",
                        plugins["sections"], out / "sections-build.log")
    if args.section_features:
        plugins["section_features"] = args.section_features.resolve()
    for key, source in (("f", "experiments/f-per-function/unit_pass.cpp"),
                        ("p", "tools/componentizer/plan/x86_ir_pass.cpp"),
                        ("u", "tools/componentizer/imports/lower.cpp"),
                        ("abi", "tools/componentizer/arena_abi_pass.cpp")):
        if key == "p" and args.p_plugin:
            plugins[key] = args.p_plugin.resolve()
            continue
        snapshot_plugin(f_revision if key == "f" else
                        abi_revision if key == "abi" else revision,
                        source, plugins[key], out / (key + "-build.log"))
    # Older compiler snapshots predate this pass. An explicit plugin override
    # supplies lowering only and may not implement the data-emission interface.
    if not args.p_plugin and (out / "koperation_data.h").exists():
        emit_koperation_data(plugins["p"], args.ir.resolve(), out)
    if args.cut_native_callees:
        plugins["indirect"] = (args.indirect_plugin.resolve() if args.indirect_plugin
                                else out / "indirect.so")
        if not args.indirect_plugin:
            snapshot_plugin(revision, "tools/componentizer/indirect/pass.cpp",
                            plugins["indirect"], out / "indirect-build.log")
    if args.machine_imports:
        plugins["machine"] = out / "machine.so"
        snapshot_plugin(revision, "tools/componentizer/imports/machine.cpp",
                        plugins["machine"], out / "machine-build.log")
    if args.irq_pairs:
        plugins["irq"] = out / "irq.so"
        snapshot_plugin(revision, "tools/componentizer/imports/irq_pairs.cpp",
                        plugins["irq"], out / "irq-build.log", ("transformutils",))
    if args.entry_context:
        plugins["context"] = out / "context.so"
        snapshot_plugin(context_revision, "tools/componentizer/imports/entry_context.cpp",
                        plugins["context"], out / "context-build.log")
    if args.checked_output_root:
        plugins["root"] = out / "root.so"
        snapshot_plugin(root_revision, "tools/componentizer/plan/entry_root/pass.cpp",
                        plugins["root"], out / "root-build.log",
                        ("transformutils",))
        plugins["root_map"] = out / "root-map.bc"
        if command(["clang", "-target", "bpf", "-O2", "-g", "-fshort-wchar",
                    "-DP_ROOT_BYTES=" + str(args.checked_output_root),
                    "-DP_ROOT_ENTRIES=" + str(args.checked_root_entries),
                    "-emit-llvm", "-c", ROOT /
                    "tools/componentizer/plan/entry_root/map.c", "-o",
                    plugins["root_map"]], out / "root-map-build.log"):
            raise RuntimeError("checked output root map build failed")
    if args.entry_inline_target:
        plugins["inline"] = out / "inline.so"
        snapshot_plugin(revision, "tools/componentizer/plan/entry_inline/pass.cpp",
                        plugins["inline"], out / "inline-build.log")
    if args.dead_stackframes:
        plugins["stackframes"] = (args.dead_stackframes_plugin.resolve()
                                  if args.dead_stackframes_plugin else
                                  out / "dead-stackframes.so")
        if not args.dead_stackframes_plugin:
            snapshot_plugin(args.dead_stackframes_revision or "HEAD",
                            "tools/componentizer/plan/dead_stackframes.cpp",
                            plugins["stackframes"], out / "dead-stackframes-build.log")
    if args.prune_dead_data:
        plugins["prune"] = out / "prune.so"
        snapshot_plugin(prune_revision,
                        "tools/componentizer/whole_kernel/prune_unit.cpp",
                        plugins["prune"], out / "prune-build.log")
    if args.lower_cttz:
        plugins["cttz"] = out / "cttz.so"
        snapshot_plugin(cttz_revision,
                        "tools/componentizer/whole_kernel/lower_cttz.cpp",
                        plugins["cttz"], out / "cttz-build.log")
    if args.lower_dynamic_memset:
        plugins["memset"] = out / "memset.so"
        snapshot_plugin(memset_revision,
                        "tools/componentizer/whole_kernel/lower_memset.cpp",
                        plugins["memset"], out / "memset-build.log",
                        ("transformutils",))
    table_path = args.p_table.resolve()
    if args.machine_imports:
        script = out / "machine_table.py"
        script.write_bytes(subprocess.check_output(
            ["git", "show", revision + ":tools/componentizer/imports/machine_table.py"],
            cwd=ROOT))
        table_path = out / "machine-table.tsv"
        if command(["python3", script, "--input", args.p_table.resolve(),
                    "--output", table_path,
                    *(["--irq-pairs"] if args.irq_pairs else [])],
                   out / "machine-table.log"):
            raise RuntimeError("machine import table failed")
    kop_env = koperation_ids_environment(args.kop_ids) if args.kop_ids else {}
    runtime = out / "arena.ll"
    if command(["clang", "-target", "bpf", "-fshort-wchar", "-O2", "-g",
                "-S", "-emit-llvm", "-x", "c", ROOT /
                "experiments/modules/net/arena-runtime.h", "-o", runtime],
               out / "arena-build.log"):
        raise RuntimeError("arena map IR failed")
    rows = []
    if args.resume and (out / "coverage.tsv").exists():
        rows = list(csv.DictReader((out / "coverage.tsv").open(),
                                   delimiter="\t"))
        if args.retry_incomplete:
            rows = [row for row in rows if row["first_failure"] != "driver_exception"]
            for row in rows:
                if row["first_failure"] in ("guest_run_failed", "guest_case_missing"):
                    row.update(guest_load="not_run", verified="not_run",
                               first_failure="")
    completed = {row["id"] for row in rows}
    if args.preflight:
        forms = out / "whole-forms.tsv"
        ready_forms = out / "whole-ready-forms.tsv"
        if command(["opt", "-load-pass-plugin=" + str(plugins["p"]),
                    "-passes=p-x86-inventory", "-disable-output",
                    args.ir.resolve()], out / "preflight.log",
                   {**os.environ, **kop_env, "P_X86_RECORD": str(forms),
                    "P_X86_READY_RECORD": str(ready_forms)}, timeout=900):
            raise RuntimeError("P x86 inventory failed")
        with (forms.open() as form_stream, table_path.open() as table_stream,
              ready_forms.open() as ready_stream):
            blocked, direct = blocked_functions(
                all_rows, form_stream, table_stream, ready_forms=ready_stream)
        with (out / "preflight.tsv").open("w") as stream:
            stream.write("id\treason_id\treason_function\tkoperation_class\n")
            for ident, (reason, operation) in sorted(blocked.items()):
                stream.write(f"{ident}\t{reason}\t"
                             f"{all_rows[reason]['function']}\t{operation}\n")
        for ident, (reason, operation) in sorted(blocked.items()):
            if ident not in chosen or str(ident) in completed:
                continue
            row = dict(all_rows[ident], link_unit=args.link_unit,
                       bpf_codegen="fail", guest_load="not_run",
                       verified="not_run", native_calls="0",
                       first_failure="unmapped_x86_operation",
                       koperation_classes=operation,
                       evidence=str(out / "preflight.tsv"))
            row.pop("unit", None)
            row.pop("constant_callback_args", None)
            rows.append(row)
            completed.add(str(ident))
        save_coverage(rows, out)
        print(f"preflight direct_unmapped={direct} "
              f"closure_unmapped={len(blocked)}", flush=True)

    selected = [index for index in sorted(chosen)
                if str(index) not in completed]
    split_input = args.ir.resolve()
    if selected and args.cut_native_callees:
        # Discover callback targets before the per-function cut discards the
        # stores and initializers that establish their source types/targets.
        split_input = out / "indirect-candidates.bc"
        if command(["opt", "-load-pass-plugin=" + str(plugins["indirect"]),
                    "-passes=ebpfos-indirect-candidates,verify", args.ir.resolve(),
                    "-o", split_input], out / "indirect-candidates.log", timeout=600):
            raise RuntimeError("whole-LTO callback candidate discovery failed")
    selection = out / "selection.txt"
    selection.write_text("".join(f"{index}\n" for index in selected))
    stream_dir = out / "stream"
    stream_dir.mkdir(exist_ok=True)
    if selected:
        with (out / "split.log").open("w") as split_log:
            process = subprocess.Popen(
                [str(splitter), "--input", str(split_input),
                 "--out", str(stream_dir), "--selection-file", str(selection),
                 *(["--native-addresses", str(args.native_addresses.resolve())]
                   if args.native_addresses else []),
                 *(["--cut-native-callees", "--native-btf-functions", str(native_btf)]
                   if native_btf else []),
                 *(["--wide-abi-fallback"] if args.wide_abi_fallback else []),
                 *(["--provider-coverage", str(args.provider_coverage.resolve())]
                   if args.provider_coverage else []),
                 *(["--provider-targets", str(args.provider_targets.resolve())]
                   if args.provider_targets else []),
                 *(["--denied-native-imports", str(args.denied_native_imports.resolve())]
                   if args.denied_native_imports else []),
                 *(["--denied-native-targets", str(args.denied_native_targets.resolve())]
                   if args.denied_native_targets else []),
                 *(["--native-authority-report", str(args.native_authority_report.resolve())]
                   if args.native_authority_report else []),
                 *(["--constant-callbacks"] if args.constant_callbacks else [])],
                cwd=ROOT, stdout=subprocess.PIPE, stderr=split_log,
                text=True, bufsize=1)
            pending = []
            received = 0
            stream_manifest = None
            stream_rows = None

            def append_result(row, unit=""):
                row["link_unit"] = args.link_unit
                row.pop("unit", None)
                row.pop("constant_callback_args", None)
                rows.append(row)
                completed.add(row["id"])
                if unit:
                    Path(unit).unlink(missing_ok=True)
                if len(rows) % args.chunk == 0:
                    save_coverage(rows, out)
                    print(f"functions={len(rows)}/{len(chosen)} "
                          f"bpf={sum(item['bpf_codegen'] == 'pass' for item in rows)}",
                          flush=True)

            def finish_one():
                row, future, unit = pending.pop(0)
                try:
                    result = future.result()
                except Exception as exc:
                    folder = out / "work" / row["id"]
                    folder.mkdir(parents=True, exist_ok=True)
                    (folder / "driver-error.log").write_text(repr(exc) + "\n")
                    result = dict(row, bpf_codegen="fail", guest_load="not_run",
                                  verified="not_run", native_calls="0",
                                  first_failure="driver_exception",
                                  koperation_classes="", evidence=str(folder))
                append_result(result, unit)

            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                for line in process.stdout:
                    if not line.startswith("READY\t"):
                        continue
                    _, ident, unit = line.rstrip("\n").split("\t", 2)
                    received += 1
                    if stream_rows is None:
                        stream_manifest = (stream_dir / "functions.tsv").open()
                        stream_rows = csv.DictReader(stream_manifest, delimiter="\t")
                    for source_row in stream_rows:
                        if int(source_row["id"]) >= int(ident):
                            break
                    else:
                        raise RuntimeError(f"missing streamed function {ident}")
                    if source_row["id"] != ident:
                        raise RuntimeError(f"streamed function order: {ident} after "
                                           f"{source_row['id']}")
                    row = dict(source_row, unit=unit)
                    if not unit:
                        unavailable = int(row.get("unavailable_native_imports", "0"))
                        append_result(dict(row, bpf_codegen="fail",
                                           guest_load="not_run", verified="not_run",
                                           native_calls="0",
                                           first_failure=("unavailable_native_import"
                                                          if unavailable else "split_invalid_ir"),
                                           koperation_classes="",
                                           evidence=str(out / "split.log")))
                        continue
                    future = pool.submit(
                        compile_unit, row, out, plugins,
                        args.bound_pairs.resolve(), table_path,
                        runtime, kop_env,
                        args.normalize_btf_lines, args.prune_dead_data,
                        args.pack_defined_abi, args.pack_defined_return,
                        args.lower_wide_mul_compare, args.machine_imports,
                        args.irq_pairs,
                        args.checked_output_root, args.constant_callbacks,
                        args.checked_root_mode, args.checked_root_entries,
                        args.entry_mode, args.entry_pointer_fields, args.entry_pointer_graph,
                        args.entry_graph_arguments, args.entry_inline_target,
                        args.optimize_entry, args.prune_dead_entry,
                        args.lower_cttz, args.lower_dynamic_memset,
                        args.root_after_lowering, args.native_addresses.resolve()
                        if args.native_addresses else None,
                        args.component_exports.resolve() if args.component_exports else None)
                    pending.append((row, future, unit))
                    if len(pending) >= args.workers * 2:
                        finish_one()
                while pending:
                    finish_one()
            if stream_manifest is not None:
                stream_manifest.close()
            rc = process.wait()
        save_coverage(rows, out)
        if split_input != args.ir.resolve():
            split_input.unlink()
        if rc or received != len(selected):
            raise RuntimeError(f"split stopped: rc={rc} "
                               f"received={received}/{len(selected)}; "
                               "resume from coverage.tsv")
    if not args.compile_only:
        compiled = [row for row in rows if row["bpf_codegen"] == "pass"
                    and row["verified"] == "not_run"]
        libbpf_static = ROOT / ".build/libbpf-syscall-probe/build/libbpf.a"
        if compiled:
            if command(["sh", ROOT / "tools/componentizer/whole_kernel/build-libbpf-syscall-probe.sh",
                        libbpf_static.parents[1]], out / "libbpf-build.log", timeout=300):
                raise RuntimeError("cannot build libbpf with syscall global-data probe")
        guests = out / "guests"
        next_batch = 1 + max((int(path.name) for path in guests.iterdir()
                              if path.is_dir() and path.name.isdigit()),
                             default=-1) if guests.exists() else 0
        for offset, start in enumerate(range(0, len(compiled), args.guest_batch)):
            number = next_batch + offset
            load_batch(compiled[start:start + args.guest_batch], out,
                       args.image.resolve(), number, args.case_timeout,
                       libbpf_static, args.entry_mode)
            save_coverage(rows, out)
            print(f"guest={number + 1} verified="
                  f"{sum(row['verified'] == 'pass' for row in compiled)}", flush=True)
    save_coverage(rows, out)
    from collections import Counter
    failures = Counter(row["first_failure"] for row in rows if row["first_failure"])
    for row in rows:
        if row["first_failure"]:
            for kind in row["koperation_classes"].split(","):
                if kind:
                    failures["kop:" + kind] += 1
    with (out / "patterns.tsv").open("w") as stream:
        stream.write("pattern\tfunctions\n")
        for key, value in failures.most_common():
            stream.write(f"{key}\t{value}\n")
    print(f"total={len(rows)} bpf={sum(row['bpf_codegen'] == 'pass' for row in rows)} "
          f"verified={sum(row['verified'] == 'pass' for row in rows)}")


if __name__ == "__main__":
    main()
