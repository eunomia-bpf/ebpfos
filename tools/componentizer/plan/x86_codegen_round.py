#!/usr/bin/env python3
"""Cut x86 Kbuild IR at discovered entries, lower target forms, and attempt BPF codegen."""
import argparse
import collections
import concurrent.futures
import csv
import os
import pathlib
import re
import resource
import subprocess

from plan import native_symbols, read_ir, records
from round import candidates


def no_core():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def roots_for(target, tables, data):
    kind, name, sources = target
    if kind == "file_class":
        module, table = name.rsplit(":", 1)
        return sorted(tables[(module, table)])
    roots = set()
    for source in sources:
        roots.update(entry for (module, _), entries in tables.items()
                     if module == source for entry in entries)
        roots.update(data[source]["exports"])
        roots.update(target for _, target in data[source]["module_entries"])
    return sorted(roots)


def failure(text):
    if "layout mismatch" in text: return "layout_mismatch"
    if "too many arguments" in text: return "bpf_call_abi"
    if "only small returns supported" in text: return "bpf_return_abi"
    if "built-in function 'memcpy' is not supported" in text: return "builtin_memcpy"
    if "unsupported signed division" in text: return "signed_division"
    if "couldn't allocate output register" in text: return "x86_register_constraint"
    if "Invalid usage of the XADD return value" in text: return "bpf_cpu_before_v3"
    if "Cannot select" in text: return "backend_cannot_select"
    if "inline asm" in text or "invalid register" in text: return "unmapped_inline_asm"
    if "Unsupported" in text or "unsupported" in text: return "backend_unsupported"
    if "LLVM ERROR" in text: return "backend_error"
    if "Segmentation fault" in text or "Stack dump:" in text: return "backend_crash"
    return "codegen_error"


def build_one(target, roots, ir, plugin, table, out, abi_plugin=None, arena_map_ir=None,
              aggregate_imports=False, import_plugin=None, bound_pairs=None,
              variadic_imports=False):
    kind, name, sources = target
    unit = out / "components" / name.replace(":", "_")
    unit.mkdir(parents=True, exist_ok=True)
    inputs = [ir / "sources" / src.removesuffix(".c") / "source.ll" for src in sources]
    if any(not path.exists() for path in inputs):
        return kind, name, ",".join(sources), len(roots), 0, "fail", "not_run", "not_run", "missing_x86_ir"
    source = inputs[0]
    if len(inputs) > 1:
        with (unit / "link.log").open("w") as log:
            linked = subprocess.run(["llvm-link", *map(str, inputs), "-S", "-o",
                                     str(unit / "linked.ll")], stdout=log, stderr=subprocess.STDOUT)
        if linked.returncode:
            return kind, name, ",".join(sources), len(roots), 0, "fail", "not_run", "not_run", "ir_link"
        source = unit / "linked.ll"
    env = os.environ.copy()
    env.update(P_X86_ROOTS=",".join(roots), P_X86_TABLE=str(table))
    if variadic_imports:
        env["P_X86_VARIADIC_RECORD"] = str((unit / "variadic-imports.tsv").resolve())
    first_ir = unit / ("pre-abi.ll" if abi_plugin else "lowered.ll")
    passes = "p-x86-closure,globaldce,p-x86-lower"
    if aggregate_imports:
        passes += ",p-x86-aggregate-imports"
    if variadic_imports:
        passes += ",p-x86-variadic-imports"
    if aggregate_imports or variadic_imports:
        passes += ",globaldce"
    command = ["opt", "-load-pass-plugin=" + str(plugin),
               "-passes=" + passes + ",verify", "-S", str(source),
               "-o", str(first_ir)]
    (unit / "lower-command.txt").write_text(" ".join(command) + "\n")
    with (unit / "lower.log").open("w") as log:
        lowered = subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT)
    detail = (unit / "lower.log").read_text(errors="replace")
    matched = re.search(r"P_X86_ROOTS matched=(\d+)", detail)
    count = int(matched.group(1)) if matched else 0
    if lowered.returncode or count == 0:
        return kind, name, ",".join(sources), len(roots), count, "fail", "not_run", "not_run", \
            "empty_closure" if count == 0 else "lowering_error"
    if abi_plugin:
        with (unit / "abi-link.log").open("w") as log:
            linked = subprocess.run(["llvm-link", str(first_ir), str(arena_map_ir),
                                     "-S", "-o", str(unit / "abi-linked.ll")],
                                    stdout=log, stderr=subprocess.STDOUT)
        if linked.returncode:
            return kind, name, ",".join(sources), len(roots), count, "fail", "not_run", "not_run", "abi_link"
        command = ["opt", "-load-pass-plugin=" + str(abi_plugin),
                   "-passes=ebpfos-arena-abi,verify", "-S", str(unit / "abi-linked.ll"),
                   "-o", str(unit / "lowered.ll")]
        (unit / "abi-command.txt").write_text(" ".join(command) + "\n")
        with (unit / "abi.log").open("w") as log:
            abi = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
        if abi.returncode:
            return kind, name, ",".join(sources), len(roots), count, "fail", "not_run", "not_run", "abi_lowering"
    codegen_ir = unit / "lowered.ll"
    if import_plugin:
        command = ["opt", "-load-pass-plugin=" + str(import_plugin),
                   "-passes=u-bound-imports,verify", "-S", str(codegen_ir),
                   "-o", str(unit / "bound.ll")]
        (unit / "bind-command.txt").write_text(" ".join(command) + "\n")
        with (unit / "bind.log").open("w") as log:
            bound = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT,
                                   env={**os.environ, "U_BOUND_PAIRS": str(bound_pairs)})
        if bound.returncode:
            return kind, name, ",".join(sources), len(roots), count, "fail", "not_run", "not_run", "import_binding"
        codegen_ir = unit / "bound.ll"
    command = ["llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
               str(codegen_ir), "-o", str(unit / "component.o")]
    (unit / "codegen-command.txt").write_text(" ".join(command) + "\n")
    with (unit / "codegen.log").open("w") as log:
        try:
            codegen = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT,
                                     timeout=60, preexec_fn=no_core)
        except subprocess.TimeoutExpired:
            return kind, name, ",".join(sources), len(roots), count, "fail", "not_run", "not_run", "codegen_timeout"
    if codegen.returncode or not (unit / "component.o").exists():
        detail = (unit / "codegen.log").read_text(errors="replace")
        return kind, name, ",".join(sources), len(roots), count, "fail", "not_run", "not_run", failure(detail)
    # A source closure is not yet a typed BPF program package. No verifier claim follows.
    return kind, name, ",".join(sources), len(roots), count, "pass", "not_run", "not_run", "unpackaged_object"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inventory", type=pathlib.Path, required=True)
    p.add_argument("--ownership-ir", type=pathlib.Path, required=True)
    p.add_argument("--build", type=pathlib.Path, required=True)
    p.add_argument("--ir", type=pathlib.Path, required=True)
    p.add_argument("--plugin", type=pathlib.Path, required=True)
    p.add_argument("--table", type=pathlib.Path, required=True)
    p.add_argument("--abi-plugin", type=pathlib.Path,
                   help="M2's generic arena argument and frame lowering pass")
    p.add_argument("--arena-map-ir", type=pathlib.Path,
                   help="BPF IR for the generic component arena map")
    p.add_argument("--aggregate-imports", action="store_true",
                   help="lower by-value aggregate imports to pointer ABI")
    p.add_argument("--variadic-imports", action="store_true",
                   help="specialize declaration varargs by argument types before arena ABI packing")
    p.add_argument("--import-plugin", type=pathlib.Path,
                   help="U's BTF-typed binding pass for generated import pairs")
    p.add_argument("--bound-pairs", type=pathlib.Path,
                   help="U's generated pairs.tsv; only bound rows are renamed")
    p.add_argument("--out", type=pathlib.Path, required=True)
    p.add_argument("--workers", type=int, default=3)
    a = p.parse_args()
    if bool(a.abi_plugin) != bool(a.arena_map_ir):
        p.error("--abi-plugin and --arena-map-ir must be supplied together")
    if bool(a.import_plugin) != bool(a.bound_pairs):
        p.error("--import-plugin and --bound-pairs must be supplied together")
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    data = read_ir(a.ownership_ir, a.inventory)
    native_symbols(data, a.build.resolve() / "modules.order")
    tables = collections.defaultdict(set)
    for kind, module, row in records(a.inventory, "PPLAN"):
        if kind == "table" and len(row) == 4:
            tables[(module, row[0])].add(row[3])
    targets = candidates(a.inventory, a.build.resolve())
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        rows = list(pool.map(lambda target: build_one(target, roots_for(target, tables, data),
                                                      a.ir.resolve(), a.plugin.resolve(),
                                                      a.table.resolve(), out,
                                                      a.abi_plugin.resolve() if a.abi_plugin else None,
                                                      a.arena_map_ir.resolve() if a.arena_map_ir else None,
                                                      a.aggregate_imports,
                                                      a.import_plugin.resolve() if a.import_plugin else None,
                                                      a.bound_pairs.resolve() if a.bound_pairs else None,
                                                      a.variadic_imports), targets))
    with (out / "coverage.tsv").open("w") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(("kind", "component", "sources", "requested_entries", "local_entries",
                         "codegen", "verifier", "difftest", "stop_reason"))
        writer.writerows(rows)
    counts = collections.Counter(row[-1] for row in rows)
    with (out / "clusters.tsv").open("w") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(("stop_reason", "components"))
        writer.writerows(counts.most_common())
    print(f"components={len(rows)} x86_ir={sum(row[-1] != 'missing_x86_ir' for row in rows)} "
          f"codegen={sum(row[5] == 'pass' for row in rows)} verifier=0 difftest=0")


if __name__ == "__main__":
    main()
