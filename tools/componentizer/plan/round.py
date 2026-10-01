#!/usr/bin/env python3
"""Run one whole-target BPF codegen round and report honest stop points."""
import argparse
import collections
import concurrent.futures
import csv
import pathlib
import re
import shlex
import subprocess

from plan import records

ROOT = pathlib.Path(__file__).resolve().parents[3]


def candidates(inventory, build):
    classes = collections.defaultdict(list)
    for kind, module, p in records(inventory, "PPLAN"):
        if kind == "table" and len(p) == 4 and module.startswith("fs/") and \
                "file_operations" in p[1]:
            classes[(module, p[0])].append(p[3])
    items = [("file_class", module + ":" + table, [module])
             for module, table in sorted(classes)]
    for obj in (build / "modules.order").read_text().splitlines():
        if not obj.startswith("drivers/"):
            continue
        name = obj.removesuffix(".o")
        mod = build / (name + ".mod")
        sources = [line.removesuffix(".o") + ".c" for line in mod.read_text().splitlines()] \
            if mod.exists() else [name + ".c"]
        items.append(("module", name, sources))
    return items


def pattern(log):
    found = set()
    for line in log.splitlines():
        if "error:" not in line and "fatal error:" not in line:
            continue
        message = line.split("error:", 1)[1].strip()
        if "Inconsistent PREEMPT_LAZY" in message:
            found.add("arch_preempt_lazy")
        elif "asm/sparsemem.h" in message:
            found.add("arch_sparsemem_header")
        elif "struct mod_arch_specific" in message:
            found.add("module_arch_type")
        elif any(name in message for name in ("p4d_", "pud_", "pmd_", "pte_", "pgd_",
                                               "PTRS_PER_P", "PMD_SHIFT", "PUD_SHIFT",
                                               "PGDIR_SHIFT", "PFN_PTE_SHIFT", "set_pte")):
            found.add("page_table_arch")
        elif "file not found" in message or "No such file" in message:
            header = re.match(r"'([^']+)' file not found", message)
            found.add("missing_header:" + header.group(1) if header else "missing_header")
        elif "unknown type name" in message or "incomplete type" in message:
            found.add("unknown_type")
        elif "undeclared" in message or "implicit function" in message:
            found.add("missing_declaration")
        elif "inline asm" in message or "invalid register" in message:
            found.add("architecture_assembly")
        elif "too many args" in message or "too many arguments" in message:
            found.add("bpf_call_abi")
        elif "unsupported" in message or "cannot select" in message:
            found.add("backend_unsupported")
        elif "clang frontend command failed" not in message:
            found.add("other_compiler_error")
    return ",".join(sorted(found)) if found else "compiler_exit_without_diagnostic"


def compile_source(source, command, out, kernel):
    path = out / "sources" / source.removesuffix(".c")
    path.mkdir(parents=True, exist_ok=True)
    if not (kernel / source).is_file():
        (path / "compile.log").write_text("source absent from pinned kernel tree\n")
        return source, False, "missing_source"
    args = list(command)
    args[-3] = str(kernel / source)
    args[-1] = str(path / "object.o")
    args[args.index("-MF") + 1] = str(path / "object.d")
    if source.startswith("drivers/"):
        args.insert(args.index("-D__KERNEL__") + 1, "-DMODULE")
    (path / "command.txt").write_text(shlex.join(args) + "\n")
    with (path / "compile.log").open("w") as log:
        done = subprocess.run(args, cwd=path, stdout=log, stderr=subprocess.STDOUT)
    message = (path / "compile.log").read_text(errors="replace")
    return source, done.returncode == 0, "" if done.returncode == 0 else pattern(message)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inventory", type=pathlib.Path, required=True)
    p.add_argument("--build", type=pathlib.Path, required=True)
    p.add_argument("--kernel", type=pathlib.Path, default=ROOT / "kernel")
    p.add_argument("--out", type=pathlib.Path, required=True)
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--previous", type=pathlib.Path)
    a = p.parse_args()
    if a.workers < 1:
        p.error("--workers must be positive")
    a.out = a.out.resolve()
    a.out.mkdir(parents=True, exist_ok=True)
    targets = candidates(a.inventory, a.build)
    sources = sorted({source for _, _, paths in targets for source in paths})
    scaffold = a.out / "scaffold"
    command = ["python3", str(ROOT / "tools/componentizer/arch/ebpf/compile.py"),
               "--source", str(a.kernel.resolve()), "--unit", "eventfd",
               "--out", str(scaffold.resolve()), "--object"]
    with (a.out / "scaffold.log").open("w") as log:
        subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
    command_path = scaffold / "object-command.txt"
    if not command_path.exists():
        raise RuntimeError("BPF arch scaffold failed; see scaffold.log")
    # Use the tested shared build's configuration, not a hand-picked subset.
    config = a.build / "include/generated/autoconf.h"
    if not config.exists():
        raise RuntimeError("shared build has no generated autoconf.h")
    (scaffold / "overlay/generated/autoconf.h").write_bytes(config.read_bytes())
    timeconst = a.build / "include/generated/timeconst.h"
    if timeconst.exists():
        (scaffold / "overlay/generated/timeconst.h").write_bytes(timeconst.read_bytes())
    base = shlex.split(command_path.read_text())
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        futures = [pool.submit(compile_source, source, base, a.out, a.kernel.resolve())
                   for source in sources]
        for future in concurrent.futures.as_completed(futures):
            source, ok, failure = future.result()
            results[source] = (ok, failure)
    rows = []
    for kind, name, paths in targets:
        failures = [results[source][1] for source in paths if not results[source][0]]
        codegen = "pass" if not failures else "fail"
        rows.append((kind, name, ",".join(paths), codegen, "not_run", "not_run",
                     "verifier" if codegen == "pass" else "codegen",
                     ",".join(sorted(set(failures))) if failures else "unpackaged_object"))
    with (a.out / "coverage.tsv").open("w") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(("kind", "component", "source_units", "codegen", "verifier",
                         "difftest", "next_stop", "reason"))
        writer.writerows(rows)
    clusters = collections.Counter(reason for row in rows for reason in row[-1].split(",")
                                   if reason and reason != "unpackaged_object")
    with (a.out / "clusters.tsv").open("w") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(("pattern", "components"))
        writer.writerows(clusters.most_common())
    counts = {stage: sum(row[index] == "pass" for row in rows)
              for stage, index in (("codegen", 3), ("verifier", 4), ("difftest", 5))}
    previous = None
    change = "baseline"
    if a.previous:
        with a.previous.open() as source:
            prior = list(csv.DictReader(source, delimiter="\t"))
        previous = {"codegen": sum(row["codegen"] == "pass" for row in prior),
                    "verifier": sum(row["verifier"] == "pass" for row in prior),
                    "difftest": sum(row["difftest"] == "pass" for row in prior)}
        old = {(row["kind"], row["component"]): row for row in prior}
        current = {(row[0], row[1]): row for row in rows}
        regressions = [name for name, row in old.items()
                       if row["difftest"] == "pass" and
                       (name not in current or current[name][5] != "pass")]
        change = ("retain_candidate" if any(counts[key] > previous[key] for key in counts)
                  and all(counts[key] >= previous[key] for key in counts)
                  and not regressions else "hold")
    summary = ("stage\tpass\ttotal\n"
               f"codegen\t{counts['codegen']}\t{len(rows)}\n"
               f"verifier\t{counts['verifier']}\t{len(rows)}\n"
               f"difftest\t{counts['difftest']}\t{len(rows)}\n"
               f"previous={previous or 'none'} recommendation={change}\n"
               "Codegen pass means a BPF object was emitted; no package, verifier load, "
               "or differential test was run.\n")
    (a.out / "summary.txt").write_text(summary)
    print(summary, end="")


if __name__ == "__main__":
    main()
