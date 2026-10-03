#!/usr/bin/env python3
"""Compile the fixed round-0 candidates with their normal Clang x86 Kbuild flags."""
import argparse
import base64
import collections
import concurrent.futures
import csv
import os
import pathlib
import re
import shlex
import subprocess

from round import candidates

def family(kind, text):
    if kind == "module_asm":
        return "others"
    if kind == "intrinsic":
        if "read_register" in text or "write_register" in text:
            return "others"
        if any(word in text for word in ("cpuid", "rdtsc", "xgetbv")):
            return "cpu_features"
        return "other_intrinsic"
    lower = text.lower()
    if text == "movq %gs:${1:a}, $0":
        return "current"
    if lower == "lock addl $$0,-4(%rsp)":
        return "barriers"
    if re.search(r'lock\s+(?:xadd|cmpxchg|xchg|bts|btr|add|sub|inc|dec|and|or)', lower) or \
            re.search(r'\bxchg[ql]\b', lower):
        return "atomics"
    if lower.strip() == "" or any(word in lower for word in ("mfence", "sfence", "lfence",
                                                            "lock addl $$0,-4(%rsp)")):
        return "barriers"
    if "%gs" in lower or "%fs" in lower:
        return "percpu"
    if any(word in lower for word in ("cpuid", "rdtsc", "rdmsr", "xgetbv")):
        return "cpu_features"
    return "others"


ANNOTATION_NOP = re.compile(
    r'^(\d+): nop\n\t\.pushsection \.discard\.annotate_insn, "M", '
    r'@progbits, 8; \.long \1b - \., [34]; \.popsection$')


def lowering(kind, asm, constraints, signature, call_kind, side_effect="0"):
    if kind == "module_asm":
        return ("module_export_metadata" if asm.startswith('.section ".export_symbol"')
                and "__export_symbol_" in asm else "unmapped")
    if kind == "intrinsic":
        return "unmapped"
    if ANNOTATION_NOP.fullmatch(asm) and signature.startswith("void (") and call_kind == "call":
        return "annotation_nop"
    if asm.startswith(".pushsection .smp_locks,") and "lock xaddl $0, $1" in asm and \
            signature == "i32 (ptr, i32, ptr)" and call_kind == "call":
        return "atomic_xadd32"
    if asm.startswith(".pushsection .smp_locks,") and "lock xaddq ${0:q}, $1" in asm and \
            signature == "i64 (ptr, i64, ptr)" and call_kind == "call":
        return "atomic_xadd64"
    if re.search(r'lock cmpxchg[ql]\s+\$[23],\s*\$1$', asm) and \
            call_kind == "call":
        if constraints.startswith("={ax},=*m,") and \
                signature in ("i32 (ptr, i32, i32, ptr)", "ptr (ptr, ptr, ptr, ptr)"):
            return "atomic_cmpxchg_old"
        if constraints.startswith("={@ccz},=*m,={ax},") and \
                signature in ("{ i8, i32 } (ptr, i32, ptr, i32)",
                              "{ i8, i64 } (ptr, i64, ptr, i64)",
                              "{ i8, ptr } (ptr, ptr, ptr, ptr)"):
            return "atomic_cmpxchg_flag"
    if re.search(r'lock\s+(?:inc|dec)[lq]\s+\$0$', asm) and call_kind == "call" and \
            constraints.startswith("=*m,") and signature in ("void (ptr, ptr)",
                                                       "i8 (ptr, ptr)"):
        return "atomic_incdec"
    if re.search(r'lock\s+bt[sr]q\s+\$[12],\s*\$0$', asm) and \
            call_kind == "call" and signature in ("void (ptr, i64)",
                                                   "i8 (ptr, i64, ptr)"):
        return "atomic_bit_update"
    if re.fullmatch(r'\s*btq\s+\$2,\s*\$1', asm) and \
            signature == "i8 (ptr, i64)" and call_kind == "call":
        return "bit_test"
    if re.search(r'lock\s+(?:andb|orb)\s+', asm) and \
            signature == "void (ptr, i32, ptr)" and call_kind == "call":
        return "atomic_byte_mask"
    if re.fullmatch(r'xchg[ql]\s+\$0,\s*\$1', asm) or \
            re.fullmatch(r'xchgq\s+\$\{0:q\},\s*\$1', asm):
        if call_kind == "call" and signature in ("i32 (ptr, i32, ptr)",
                                                  "i64 (ptr, i64, ptr)"):
            return "atomic_xchg"
    if asm == "tzcnt $1,$0" and signature == "i64 (i64)" and call_kind == "call":
        return "count_trailing_zeros"
    if asm in ("bsrl $1,$0", "bsrq $1,${0:q}") and \
            constraints == "=r,r,0,~{dirflag},~{fpsr},~{flags}" and \
            signature == ("i32 (i32, i32)" if asm.startswith("bsrl") else
                          "i32 (i64, i32)") and call_kind == "call" and \
            side_effect == "0":
        return "ir_bsr32" if asm.startswith("bsrl") else "ir_bsr64"
    if asm == "call __put_user_${4:c}" and \
            constraints.startswith("={cx},={rsp},0,{rax},i,{rsp},") and \
            signature.startswith("{ ptr, i64 } (ptr, i") and call_kind == "call":
        return "user_put_import"
    if asm == "call __get_user_${4:c}" and \
            constraints.startswith("={ax},={rdx},={rsp},0,i,{rsp},") and \
            signature in ("{ ptr, i8, i64 } (ptr, i64, i64)",
                          "{ ptr, i16, i64 } (ptr, i64, i64)",
                          "{ ptr, i32, i64 } (ptr, i64, i64)",
                          "{ ptr, i64, i64 } (ptr, i64, i64)") and call_kind == "call":
        return "user_get_import"
    if asm == "movq %gs:${1:a}, $0" and signature == "i64 (ptr)" and call_kind == "call":
        return "current_task"
    if "__jump_table" in asm and "${2:l}" in asm and \
            signature == "void (ptr, i1)" and call_kind == "callbr":
        return "static_key_import"
    if asm == "lock addl $$0,-4(%rsp)" and signature == "void ()":
        return "full_barrier_import"
    if asm == "" and signature == "void ()":
        return "empty_compiler_asm"
    return "unmapped"


def compile_unit(source, build, out, plugin):
    unit = out / "sources" / source.removesuffix(".c")
    unit.mkdir(parents=True, exist_ok=True)
    src = pathlib.Path(source)
    saved = build / src.parent / ("." + src.stem + ".o.cmd")
    if not saved.exists():
        (unit / "compile.log").write_text("missing Kbuild saved command\n")
        return source, "missing_command", "not_run"
    line = saved.read_text().splitlines()[0].split(" ; ", 1)[0]
    command = shlex.split(line.split(":=", 1)[1])
    command = [arg for arg in command if not arg.startswith(("-Wp,-MMD", "-fpass-plugin="))]
    command[0] = "clang"
    command.remove("-c")
    command += ["-S", "-emit-llvm"]
    command[command.index("-o") + 1] = str((unit / "source.ll").resolve())
    (unit / "command.txt").write_text(shlex.join(command) + "\n")
    with (unit / "compile.log").open("w") as log:
        compiled = subprocess.run(command, cwd=build, stdout=log, stderr=subprocess.STDOUT)
    if compiled.returncode:
        return source, "fail", "not_run"
    with (unit / "inventory.log").open("w") as log:
        scanned = subprocess.run(["opt", "-load-pass-plugin=" + str(plugin),
                                  "-passes=p-x86-inventory", "-disable-output",
                                  str(unit / "source.ll")], stdout=log,
                                 stderr=subprocess.STDOUT,
                                 env={**os.environ,
                                      "P_X86_RECORD": str((unit / "forms.tsv").resolve())})
    return source, "pass", "pass" if scanned.returncode == 0 else "fail"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=pathlib.Path, required=True)
    parser.add_argument("--build", type=pathlib.Path, required=True)
    parser.add_argument("--plugin", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    build, out, plugin = args.build.resolve(), args.out.resolve(), args.plugin.resolve()
    out.mkdir(parents=True, exist_ok=True)
    targets = candidates(args.inventory, build)
    sources = sorted({source for _, _, units in targets for source in units})
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = dict((source, (compiled, scanned)) for source, compiled, scanned in
                       pool.map(lambda source: compile_unit(source, build, out, plugin), sources))
    with (out / "source-coverage.tsv").open("w") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(("source", "x86_ir", "inventory"))
        writer.writerows((source, *results[source]) for source in sources)
    forms = collections.defaultdict(lambda: {"sites": 0, "sources": set(), "components": set()})
    users = collections.defaultdict(set)
    for kind, component, units in targets:
        for source in units:
            users[source].add(component)
    for source in sources:
        path = out / "sources" / source.removesuffix(".c") / "forms.tsv"
        if not path.exists():
            continue
        with path.open() as file:
            for row in csv.reader(file, delimiter="\t"):
                if len(row) != 7:
                    raise ValueError(f"malformed form record in {path}: {row}")
                key = (row[0], row[1], row[2], row[3], row[5], row[6])
                forms[key]["sites"] += 1
                forms[key]["sources"].add(source)
                forms[key]["components"].update(users[source])
    with (out / "forms.tsv").open("w") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(("id", "kind", "family", "asm_or_intrinsic_b64", "constraints_b64",
                         "signature_b64", "side_effect", "call_kind", "sites", "sources",
                         "components", "lowering"))
        for index, (key, record) in enumerate(sorted(forms.items()), 1):
            kind, form, constraints, signature, side_effect, call_kind = key
            decoded = base64.b64decode(form).decode(errors="replace")
            constraint_text = base64.b64decode(constraints).decode(errors="replace")
            signature_text = base64.b64decode(signature).decode(errors="replace")
            writer.writerow((index, kind, family(kind, decoded), form, constraints,
                             signature, side_effect, call_kind, record["sites"],
                             len(record["sources"]), len(record["components"]),
                             lowering(kind, decoded, constraint_text, signature_text,
                                      call_kind, side_effect)))
    print(f"targets={len(targets)} sources={len(sources)} "
          f"x86_ir={sum(v[0] == 'pass' for v in results.values())} "
          f"inventory={sum(v[1] == 'pass' for v in results.values())} "
          f"forms={len(forms)}")


if __name__ == "__main__":
    main()
