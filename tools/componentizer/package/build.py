#!/usr/bin/env python3
"""Compile unchanged ops callbacks and emit a frame wrapper plus package."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from btf import BTF
from plan import resolve
from seal import seal
from wrapper import block_wrapper, file_wrapper, net_wrapper
from x86_frontend import lower_closure, source_ir

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/componentizer/imports"))
from compile_in import compile_commands, linked_objects, symbol_index


def run(argv, log, env=None):
    with log.open("w") as output:
        subprocess.run([str(part) for part in argv], cwd=ROOT, env=env,
                       stdout=output, stderr=subprocess.STDOUT, check=True)


def plugin(source, output, log):
    flags = subprocess.check_output(
        ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "passes"],
        text=True).split()
    run(["clang++", "-fPIC", "-shared", ROOT / source, "-o", output,
         *flags, "-Wl,-z,defs"], log)


def foreign_contract(target):
    """Find an existing foreign-object effect contract by its root symbol."""
    matches = []
    for path in sorted((ROOT / "experiments/modules").glob("**/*-foreign-handles.tsv")):
        if re.search(r"^root\t" + re.escape(target) + r"\t", path.read_text(), re.M):
            matches.append(path)
    if len(matches) > 1:
        raise ValueError(f"multiple foreign-object contracts for {target}: {matches}")
    return matches[0] if matches else None


def link_object(methods, wrapper, output, folder, abi_plugin=None):
    run(["clang", "-target", "bpf", *(["-fshort-wchar"] if abi_plugin else []),
         "-O2", "-g", "-emit-llvm", "-c",
         wrapper, "-o", folder / "wrapper.bc"], folder / "wrapper.log")
    inputs = [*methods, folder / "wrapper.bc"]
    if abi_plugin:
        runtime = folder / "arena.ll"
        run(["clang", "-target", "bpf", "-fshort-wchar", "-O2", "-g",
             "-S", "-emit-llvm", "-x", "c",
             ROOT / "experiments/modules/net/arena-runtime.h", "-o", runtime],
            folder / "arena.log")
        inputs.append(runtime)
    run(["llvm-link", *inputs, "-o",
         folder / "linked.bc"], folder / "link.log")
    optimized_input = folder / "linked.bc"
    if abi_plugin:
        run(["opt", "-load-pass-plugin=" + str(abi_plugin),
             "-passes=ebpfos-arena-abi,verify", optimized_input,
             "-o", folder / "abi.bc"], folder / "abi.log")
        optimized_input = folder / "abi.bc"
    run(["opt", "-passes=default<O2>,verify", optimized_input,
         "-o", folder / "optimized.bc"], folder / "opt.log")
    # Source atomic fetch-add needs the BPF v3 fetch encoding.
    run(["llc", "-march=bpf", "-mcpu=v3", "-filetype=obj", folder / "optimized.bc",
         "-o", output], folder / "llc.log")
    imports = subprocess.check_output(["llvm-nm", "-u", str(output)], text=True)
    unknown = [line.split()[-1] for line in imports.splitlines()
               if not line.split()[-1].startswith(("bpf_ebpfos_effect_",
                                                    "bpf_ebpfos_import_",
                                                    "bpf_arena_"))]
    if unknown:
        raise ValueError(f"unresolved non-effect imports: {unknown}")


def diagnose_block_closure(input_ir, target, folder):
    """Expose callback blockers behind an unsupported pointer frame."""
    try:
        closure = folder / "callback-closure.ll"
        bitcode = folder / "callback-closure.bc"
        run(["llvm-extract", "-recursive", "-func=" + target, "-S", input_ir,
             "-o", closure], folder / "callback-extract.log")
        run(["llvm-as", closure, "-o", bitcode], folder / "callback-as.log")
        with (folder / "callback-undefined.txt").open("w") as output:
            subprocess.run(["llvm-nm", "-u", str(bitcode)], stdout=output,
                           check=True)
        with (folder / "callback-llc.log").open("w") as output:
            code = subprocess.run(["llc", "-march=bpf", "-mcpu=v3",
                                   "-filetype=obj", str(bitcode), "-o",
                                   str(folder / "callback-closure.o")],
                                  stdout=output, stderr=subprocess.STDOUT).returncode
        (folder / "callback-llc-status.txt").write_text(str(code) + "\n")
    except subprocess.CalledProcessError as error:
        (folder / "callback-diagnostic-error.txt").write_text(str(error) + "\n")


def make_plan(plans, out, handle_base=None, advanced=False):
    result = dict(plans[0])
    if len(plans) > 1:
        result["tables"] = [plan["table"] for plan in plans]
        result["table"] = "+".join(result["tables"])
        result["methods"] = [item for plan in plans for item in plan["methods"]]
    result["method_mask"] = 0
    for plan in plans:
        result["method_mask"] |= sum(1 << item["method_id"]
                                     for item in plan["methods"])
    if result["ops_type"] == "net_device_ops" and len(plans) == 1:
        wrapper = net_wrapper(plans[0], advanced)
    elif result["ops_type"] == "file_operations" and handle_base is not None:
        wrapper = file_wrapper(plans, handle_base)
        result["handle_base"] = handle_base
    elif result["ops_type"] in ("block_device_operations", "blk_mq_ops") and len(plans) == 1:
        wrapper = block_wrapper(plans[0])
    else:
        raise ValueError(f"no canonical call-frame ABI for {result['ops_type']}")
    (out / "package-plan.json").write_text(json.dumps(result, indent=2) + "\n")
    (out / "wrapper.c").write_text(wrapper)
    return result


def select_file_methods(plans, input_ir, out):
    """Keep only source-defined callbacks with a published frame adapter."""
    defined = set(re.findall(r"^define\b[^\n]*@([A-Za-z_]\w*)\(",
                             input_ir.read_text(), re.M))
    supported = {"read_iter", "write_iter", "read", "write", "llseek"}
    skipped = []
    for plan in plans:
        selected = []
        for item in plan["methods"]:
            reason = ("no_frame_adapter" if item["name"] not in supported else
                      "external_callback" if item["target"] not in defined else "")
            if reason:
                skipped.append((plan["table"], item["name"], item["target"], reason))
            else:
                selected.append(item)
        plan["methods"] = selected
    (out / "unsupported-methods.tsv").write_text(
        "table\tmethod\ttarget\treason\n" +
        "".join("\t".join(row) + "\n" for row in skipped))
    if not any(plan["methods"] for plan in plans):
        raise ValueError("no source-defined file route method has a frame adapter")


def compile_file_callbacks(plans, input_ir, build, out):
    """Compile a uniquely linked C definition for a referenced file callback."""
    defined = set(re.findall(r"^define\b[^\n]*@([A-Za-z_]\w*)\(",
                             input_ir.read_text(), re.M))
    missing = {item["target"] for plan in plans for item in plan["methods"]
               if item["target"] not in defined}
    if not missing:
        return input_ir
    commands = compile_commands(build)
    owners = symbol_index(commands, missing, linked_objects(build))
    slices, rows, groups = [], [], {}
    for target in sorted(missing):
        matches = owners[target]
        if len(matches) != 1:
            rows.append((target, "ambiguous" if matches else "not_linked", ""))
            continue
        owner = next(iter(matches))
        location = Path(commands[owner][0])
        if not location.is_absolute():
            location = build / location
        try:
            source = location.resolve().relative_to(ROOT / "kernel")
        except ValueError:
            rows.append((target, "outside_kernel_source", ""))
            continue
        groups.setdefault(owner, (source, []))[1].append(target)
    for source, targets in groups.values():
        folder = out / "imports" / source.with_suffix("")
        folder.mkdir(parents=True, exist_ok=True)
        try:
            run([sys.executable,
                 ROOT / "tools/componentizer/arch/ebpf/compile-source.py",
                 source, "--opt", "0", "--kbuild-build", build,
                 "--out", folder / "source"], folder / "compile.log")
            imported = folder / "source/source.ll"
            slice_ir = folder / "slice.ll"
            run(["llvm-extract", "-recursive",
                 *("-func=" + target for target in targets), "-S",
                 imported, "-o", slice_ir], folder / "extract.log")
            slices.append(slice_ir)
            rows.extend((target, "compiled", str(source)) for target in targets)
        except (subprocess.CalledProcessError, ValueError):
            rows.extend((target, "compile_failed", str(source)) for target in targets)
    (out / "file-imports.tsv").write_text(
        "target\tstatus\tsource\n" +
        "".join("\t".join(row) + "\n" for row in rows))
    if not slices:
        return input_ir
    combined = out / "file-imports.ll"
    run(["llvm-link", input_ir, *slices, "-S", "-o", combined],
        out / "file-imports-link.log")
    return combined


def build(args):
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    btf = BTF(args.btf.read_text())
    source = args.source.removeprefix("kernel/")
    source_dir = out / "source"
    if args.frontend == "x86":
        if not args.x86_plugin or not args.import_plugin or not args.bound_pairs:
            raise ValueError("x86 frontend needs P plugin and U bound import inputs")
        if args.source_ir:
            input_ir = args.source_ir.resolve()
        else:
            if not args.x86_build:
                raise ValueError("x86 frontend needs --source-ir or --x86-build")
            input_ir = source_ir(source, args.x86_build.resolve(), source_dir,
                                 args.x86_plugin.resolve())
            if input_ir is None:
                raise ValueError(f"x86 IR compile failed for {source}")
    else:
        compiler = [sys.executable,
                    ROOT / "tools/componentizer/arch/ebpf/compile-source.py",
                    source, "--opt", "0", "--out", source_dir]
        for config in args.config:
            compiler += ["--config", config]
        saved = (args.build / Path(source).parent /
                 ("." + Path(source).stem + ".o.cmd"))
        if saved.exists():
            compiler += ["--kbuild-build", args.build]
        run(compiler, out / "source-compile.log")
        input_ir = source_dir / "source.ll"
    plans = [resolve(btf, args.contract, table, args.route_header,
                     ROOT / "kernel" / source, input_ir) for table in args.table]
    if len({plan["ops_type"] for plan in plans}) != 1:
        raise ValueError("grouped tables must share an ops type")
    if len({plan["source"] for plan in plans}) != 1:
        raise ValueError("grouped tables must share a source translation unit")
    if plans[0]["ops_type"] == "file_operations" and args.handle_base is None:
        raise ValueError("file_operations packages need --handle-base")
    required_file_methods = {
        (plan["table"], item["name"], item["target"])
        for plan in plans for item in plan["methods"]
    } if plans[0]["ops_type"] == "file_operations" else set()
    if plans[0]["ops_type"] == "file_operations" and args.frontend == "arch":
        input_ir = compile_file_callbacks(plans, input_ir, args.build.resolve(), out)
    if plans[0]["ops_type"] == "file_operations":
        select_file_methods(plans, input_ir, out)
    target_names = sorted({item["target"] for plan in plans
                           for item in plan["methods"]
                           if not item["target"].startswith("eth_")})
    plugin_source = ({"file_operations": "tools/componentizer/iter_effect_pass.cpp",
                      "net_device_ops": "tools/componentizer/net_effect_pass.cpp"}
                     .get(plans[0]["ops_type"]))
    effect_plugin = out / "effect-pass.so"
    if plugin_source:
        plugin(plugin_source, effect_plugin, out / "effect-pass-build.log")
    method_ir = []
    advanced = False
    if plans[0]["ops_type"] == "file_operations":
        for target in target_names:
            folder = out / "methods" / target
            folder.mkdir(parents=True, exist_ok=True)
            try:
                candidate_ir = (lower_closure(input_ir, target, folder,
                                              args.x86_plugin.resolve(),
                                              args.import_plugin.resolve(),
                                              args.bound_pairs.resolve())
                                if args.frontend == "x86" else input_ir)
                effects = folder / "effects.ll"
                env = dict(os.environ, EBPFOS_EFFECT_ENTRIES=target)
                run(["opt", "-load-pass-plugin=" + str(effect_plugin),
                     "-passes=ebpfos-iterator-effects,verify", "-S", candidate_ir,
                     "-o", effects], folder / "effect-lowering.log", env)
                isolated = folder / "isolated.ll"
                run(["llvm-extract", "-recursive", "-func=" + target, "-S", effects,
                     "-o", isolated], folder / "extract.log")
                one = [dict(plan, methods=[item for item in plan["methods"]
                                           if item["target"] == target])
                       for plan in plans]
                probe = folder / "probe"
                probe.mkdir(exist_ok=True)
                (probe / "wrapper.c").write_text(
                    file_wrapper(one, args.handle_base))
                link_object([isolated], probe / "wrapper.c", probe / "provider.bpf.o",
                            probe, args.abi_plugin if args.frontend == "x86" else None)
                method_ir.append(isolated)
            except (subprocess.CalledProcessError, ValueError) as error:
                (folder / "unsupported.txt").write_text(str(error) + "\n")
                for plan in plans:
                    plan["methods"] = [item for item in plan["methods"]
                                       if item["target"] != target]
        available = {(plan["table"], item["name"], item["target"])
                     for plan in plans for item in plan["methods"]}
        missing = sorted(required_file_methods - available)
        (out / "missing-file-methods.tsv").write_text(
            "table\tmethod\ttarget\n" +
            "".join("\t".join(item) + "\n" for item in missing))
        if missing:
            raise ValueError(f"file package lacks {len(missing)} routed methods")
        if args.frontend == "arch" and len(method_ir) > 1:
            # Per-method probes share source definitions; link their union once.
            targets = sorted({item["target"] for plan in plans
                              for item in plan["methods"]})
            effects = out / "file-effects.ll"
            env = dict(os.environ, EBPFOS_EFFECT_ENTRIES=",".join(targets))
            run(["opt", "-load-pass-plugin=" + str(effect_plugin),
                 "-passes=ebpfos-iterator-effects,verify", "-S", input_ir,
                 "-o", effects], out / "file-effects.log", env)
            combined = out / "file-methods.ll"
            run(["llvm-extract", "-recursive",
                 *("-func=" + target for target in targets), "-S",
                 effects, "-o", combined], out / "file-methods.log")
            method_ir = [combined]
    elif plans[0]["ops_type"] in ("net_device_ops", "block_device_operations",
                                  "blk_mq_ops"):
        contract_plugin = None
        for target in target_names:
            folder = out / "methods" / target
            folder.mkdir(parents=True, exist_ok=True)
            isolated = folder / "isolated.ll"
            try:
                if args.frontend == "x86":
                    isolated = lower_closure(input_ir, target, folder,
                                             args.x86_plugin.resolve(),
                                             args.import_plugin.resolve(),
                                             args.bound_pairs.resolve())
                else:
                    run(["llvm-extract", "-func=" + target, "-S", input_ir,
                         "-o", isolated], folder / "extract.log")
                foreign = foreign_contract(target)
                if foreign:
                    if contract_plugin is None:
                        contract_plugin = out / "foreign-pass.so"
                        plugin("tools/componentizer/foreign_handle_pass.cpp",
                               contract_plugin, out / "foreign-pass-build.log")
                    lowered = folder / "foreign.ll"
                    env = dict(os.environ, EBPFOS_FOREIGN_CONTRACT=str(foreign))
                    run(["opt", "-load-pass-plugin=" + str(contract_plugin),
                         "-passes=ebpfos-foreign-handles,verify", "-S", isolated,
                         "-o", lowered], folder / "foreign.log", env)
                    isolated = lowered
                    if any(item["target"] == target and
                           item["name"] == "ndo_start_xmit"
                           for item in plans[0]["methods"]):
                        advanced = True
                if plans[0]["ops_type"] == "net_device_ops":
                    lowered = folder / "effects.ll"
                    env = dict(os.environ, EBPFOS_NET_ENTRIES=target)
                    run(["opt", "-load-pass-plugin=" + str(effect_plugin),
                         "-passes=ebpfos-net-effects,verify", "-S", isolated,
                         "-o", lowered], folder / "effects.log", env)
                    isolated = lowered
                method_ir.append(isolated)
            except (subprocess.CalledProcessError, ValueError) as error:
                (folder / "unsupported.txt").write_text(str(error) + "\n")
                for plan in plans:
                    plan["methods"] = [item for item in plan["methods"]
                                       if item["target"] != target]
        # Probe each remaining method in isolation. Unknown imports or BPF
        # codegen failures mean that method cannot enter this package.
        good = []
        for item in list(plans[0]["methods"]):
            folder = out / "probes" / item["name"]
            folder.mkdir(parents=True, exist_ok=True)
            one = dict(plans[0], methods=[item])
            target_ir = [ir for ir in method_ir
                         if ir.parent.name == item["target"]]
            try:
                wrapper = (net_wrapper(one, advanced) if one["ops_type"] == "net_device_ops"
                           else block_wrapper(one))
                (folder / "wrapper.c").write_text(wrapper)
                link_object(target_ir, folder / "wrapper.c", folder / "probe.bpf.o", folder,
                            args.abi_plugin if args.frontend == "x86" else None)
                good.append(item)
            except (subprocess.CalledProcessError, ValueError) as error:
                (folder / "unsupported.txt").write_text(str(error) + "\n")
                if (isinstance(error, ValueError) and
                    "source-compatible pointer adapter" in str(error) and
                    one["ops_type"] in ("block_device_operations", "blk_mq_ops")):
                    diagnose_block_closure(input_ir, item["target"], folder)
        plans[0]["methods"] = good
        target_names = {item["target"] for item in good}
        method_ir = [ir for ir in method_ir if ir.parent.name in target_names]
    if not any(plan["methods"] for plan in plans):
        raise ValueError("no route method can be packaged")
    result = make_plan(plans, out, args.handle_base, advanced)
    object_path = out / "generated.bpf.o"
    link_object(method_ir, out / "wrapper.c", object_path, out,
                args.abi_plugin if args.frontend == "x86" else None)
    seal(object_path, args.btf, out / "package-plan.json", out / "package")
    print(f"PACKAGE_BUILD tables={result['table']} methods={len(result['methods'])} "
          f"mask=0x{result['method_mask']:x} package={out / 'package'}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--btf", type=Path, required=True)
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--table", action="append", required=True)
    parser.add_argument("--route-header", type=Path, required=True)
    parser.add_argument("--handle-base", type=lambda value: int(value, 0))
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--config", action="append", default=[],
                        help="enabled Kconfig guard for a source ops-table reference")
    parser.add_argument("--frontend", choices=("arch", "x86"), default="arch")
    parser.add_argument("--x86-build", type=Path)
    parser.add_argument("--source-ir", type=Path)
    parser.add_argument("--x86-plugin", type=Path)
    parser.add_argument("--import-plugin", type=Path)
    parser.add_argument("--bound-pairs", type=Path)
    parser.add_argument("--abi-plugin", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    build(parser.parse_args())


if __name__ == "__main__":
    main()
