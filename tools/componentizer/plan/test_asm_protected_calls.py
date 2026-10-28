"""Scoped protected CALL compiler controls; host checks claim no admission."""

import argparse

import gzip

import json

import os

from pathlib import Path

import re

import subprocess

ROOT = Path(__file__).resolve().parents[3]

commands = []

def run(label, argv, env=None, expected_success=True):
    argv = list(map(str, argv))
    result = subprocess.run(argv, env=env, capture_output=True)
    with gzip.open(out / (label + ".log.gz"), "wb") as log:
        log.write(result.stdout + result.stderr)
    commands.append(dict(label=label, argv=argv, returncode=result.returncode))
    assert (result.returncode == 0) == expected_success, (
        label, result.stdout.decode(errors="replace"), result.stderr.decode(errors="replace"))
    return result.stdout.decode(errors="replace")

aggregate = "{ i64, ptr, ptr, i64 }"

def inject_after_merge(text, instructions, global_declaration):
    return text[:merged.end()] + "\n" + instructions + text[merged.end():] + "\n" + global_declaration + "\n"

def remove_descriptor(text):
    def remove(match):
        fields = [field.strip() for field in match.group(2).split(",")]
        fields.remove(descriptor.group(1))
        return match.group(1) + ", ".join(fields) + match.group(3)
    return re.sub(r"(!ebpfos\.koperation\.bindings = !\{)([^\n]*)(\})", remove, text)

rows = []


def main():
    global accepted, args, case_env, cases, catalog, descriptor, disassembly, env, high, i, index, low, merged, name, old, old_env, option, out, parser, read, rebounds, receipt, recovery_offsets, register, report, result, row, source, text, variable, wrong
    parser = argparse.ArgumentParser(description=__doc__)
    for option, variable in (("plugin", "ASM_FILE_BATCH_PLUGIN"),
                             ("lower-plugin", "ASM_INLINE_PLUGIN"),
                             ("bindings-plugin", "KOP_BINDINGS_PLUGIN"),
                             ("btf", "EBPFOS_TYPE_BTF")):
        parser.add_argument("--" + option, type=Path, default=os.environ.get(variable))
    parser.add_argument("--absent-btf", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    for option in ("plugin", "lower_plugin", "bindings_plugin", "btf"):
        if getattr(args, option) is None:
            parser.error("--" + option.replace("_", "-") + " is required")
        setattr(args, option, Path(getattr(args, option)).resolve())
    args.out.mkdir(parents=True, exist_ok=True)
    out = args.out.resolve()
    run("driver", ["clang-18", "-target", "x86_64-linux-gnu", "-O2", "-g",
                   "-emit-llvm", "-c", ROOT / "experiments/p-inline-asm/protected_call_driver.c",
                   "-o", out / "driver.bc"])
    run("assemble", ["llvm-mc-18", "-triple=x86_64-pc-linux-gnu", "-filetype=obj",
                     ROOT / "tools/componentizer/plan/fixtures/asm_protected_calls.S",
                     "-o", out / "calls.o"])
    run("native", ["clang-18", "-O2", "-g", "-static", "-mno-red-zone",
        "-fuse-ld=lld-18", "-Wl,-Map="+str(out/"native.map"), "-DNATIVE_ORACLE",
        ROOT/"experiments/p-inline-asm/protected_call_driver.c", out/"calls.o",
        "-o", out/"native.elf"])
    catalog = dict(functions=[dict(function="protected_call_leaf" + str(i), size=1,
        source_candidates=[dict(object=str(out / "calls.o"), nonrelocated_bytes_match=True)])
        for i in range(2)])
    catalog["linker_map"]=str(out/"native.map")
    (out / "catalog.json").write_text(json.dumps(catalog))
    (out / "features.tsv").write_text("7 0\n")
    env = dict(os.environ, EBPFOS_TYPE_BTF=str(args.btf),
               EBPFOS_ASM_FILES_CATALOG=str(out / "catalog.json"),
               EBPFOS_ASM_FILES_FEATURES=str(out / "features.tsv"),
               EBPFOS_ASM_FILES_IMAGE=str(out/"native.elf"))
    run("bindings", ["opt-18", "-load-pass-plugin=" + str(args.bindings_plugin),
                     "-passes=ebpfos-koperation-bindings,verify", "-S", out / "driver.bc",
                     "-o", out / "bound.ll"], env)
    source = (out / "bound.ll").read_text()
    descriptor = re.search(r'(!\d+) = !\{!"fault_call", i32 ([1-9]\d*)\}', source)
    assert descriptor, "Matching image BTF must contain the real fault_call descriptor"
    merged = re.search(r"^  (%\S+) = phi \{ i64, ptr, ptr, i64 \}.*$", source, re.M)
    assert merged, "Family must retain Clang's shared RSP read and merged result"
    assert len(re.findall(r"\bcall i64 @llvm\.read_register\.i64\(metadata", source)) == 2
    assert len(re.findall(r"\bcall void @llvm\.write_register\.i64\(metadata", source)) == 2
    cases = {"intact": (source, True), "descriptor_absent": (remove_descriptor(source), False)}
    wrong = source.replace(r"\0A.long 3\0A", r"\0A.long 9\0A")
    assert wrong != source
    cases["wrong_handler"] = (wrong, False)
    cases["aggregate_escape"] = (inject_after_merge(source,
        "  store " + aggregate + " " + merged.group(1) + ", ptr @escaped_result",
        "@escaped_result = global " + aggregate + " zeroinitializer"), False)
    for index, register in ((1, "di"), (2, "si")):
        cases["observed_" + register] = (inject_after_merge(source,
            "  %observed_pointer = extractvalue " + aggregate + " " + merged.group(1) + ", " + str(index) +
            "\n  store ptr %observed_pointer, ptr @escaped_pointer",
            "@escaped_pointer = global ptr null"), False)
    read = re.search(r"^  %\S+ = (?:tail )?call i64 @llvm\.read_register\.i64\(metadata .*?$", source, re.M)
    assert read
    cases["set_df"] = (source[:read.start()] +
        '  call void asm sideeffect "std", "~{dirflag},~{fpsr},~{flags}"()\n' + source[read.start():], False)
    if args.absent_btf:
        old_env = dict(env, EBPFOS_TYPE_BTF=str(args.absent_btf.resolve()))
        run("old-image-bindings", ["opt-18", "-load-pass-plugin=" + str(args.bindings_plugin),
            "-passes=ebpfos-koperation-bindings,verify", "-S", out / "driver.bc",
            "-o", out / "old-bound.ll"], old_env)
        old = (out / "old-bound.ll").read_text()
        assert not re.search(r'!\{!"fault_call", i32 [1-9]\d*\}', old)
        cases["old_image_absent"] = (old, False)
    for name, (text, accepted) in cases.items():
        (out / (name + ".ll")).write_text(text)
        case_env = dict(env, EBPFOS_ASM_FILES_REPORT=str(out / (name + ".report.json")))
        run(name + "-lift", ["opt-18", "-load-pass-plugin=" + str(args.plugin),
            "-passes=ebpfos-asm-file-batch,default<O2>,verify", "-S", out / (name + ".ll"),
            "-o", out / (name + ".out.ll")], case_env)
        result = (out / (name + ".out.ll")).read_text()
        report = json.loads((out / (name + ".report.json")).read_text())
        rebounds = sum(row.get("rebound_protected_call_sites", 0) for row in report["functions"])
        assert rebounds == (3 if accepted else 0), (name, report)
        if accepted:
            assert result.count("callbr i64 asm sideeffect") == 3
            assert result.count("!ebpfos.asm.protected-call") == 3
            assert "@llvm.read_register" not in result and "@llvm.write_register" not in result
            assert "1: call protected_call_leaf" not in result
            run(name + "-codegen", ["llc-18", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
                out / (name + ".out.ll"), "-o", out / (name + ".o")])
            disassembly = run(name + "-relocations", ["llvm-objdump-18", "-dr", out / (name + ".o")])
            (out / (name + ".disassembly")).write_text(disassembly)
            assert len(re.findall(r"85 10 00 00", disassembly)) == 3, disassembly
            assert disassembly.count("R_BPF_64_32") >= 3, disassembly
            # LLVM may merge the two fault blocks and put one before its CALL.
            # Every protected bundle must still target its local forward stub.
            recovery_offsets = re.findall(
                r"\be5 00 ([0-9a-f]{2}) ([0-9a-f]{2}) 00 00 00 00\b", disassembly)
            assert len(recovery_offsets) == 3, disassembly
            assert all(int(high + low, 16) == 2 for low, high in recovery_offsets), disassembly
        else:
            assert result.count("1: call protected_call_leaf") == 3, (name, result)
            assert "!ebpfos.asm.protected-call" not in result
        run(name + "-requirements", ["opt-18", "-load-pass-plugin=" + str(args.lower_plugin),
            "-passes=p-x86-require-lowered,verify", out / (name + ".out.ll"), "-disable-output"],
            expected_success=accepted)
        rows.append(dict(control=name, rebound_calls=rebounds, expected_lowered=accepted))
    with gzip.open(out / "controls.json.gz", "wt") as receipt:
        json.dump(dict(controls=rows, commands=commands), receipt, indent=2)
    print(str(len(rows)) + " protected CALL compiler controls passed; host only, no admission claim.")
