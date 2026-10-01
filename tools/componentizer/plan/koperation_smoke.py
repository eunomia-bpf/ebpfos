#!/usr/bin/env python3
"""Compile every ready x86 asm form through the IR pass to BPF ELF."""
import argparse
import base64
import csv
import os
import pathlib
import re
import subprocess


def ir_string(text):
    return "".join(f"\\{ord(char):02X}" if char in '\\"\n\r\t' or
                   ord(char) < 32 else char for char in text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table", type=pathlib.Path, required=True)
    parser.add_argument("--plugin", type=pathlib.Path, required=True)
    parser.add_argument("--xadd-id", type=int, required=True)
    parser.add_argument("--atomic-id", type=int, required=True)
    parser.add_argument("--atomic32-id", type=int)
    parser.add_argument("--bit64-id", type=int)
    parser.add_argument("--barrier-id", type=int)
    parser.add_argument("--tzcnt64-id", type=int)
    parser.add_argument("--load32-id", type=int)
    parser.add_argument("--current-task-id", type=int)
    parser.add_argument("--cmp-mask-id", type=int)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with args.table.open() as file:
        rows = [row for row in csv.DictReader(file, delimiter="\t")
                if row["lowering"].startswith("kop_")]
    functions = []
    for row in rows:
        signature = base64.b64decode(row["signature_b64"]).decode()
        match = re.fullmatch(r"(.+) \((.*)\)", signature)
        if not match:
            raise ValueError(signature)
        result_type, params = match.groups()
        types = params.split(", ") if params else []
        width = 32 if "atomic32" in row["lowering"] or \
            row["lowering"] == "kop_load32" else 64
        name = f"kop_smoke_{row['id']}"
        asm = ir_string(base64.b64decode(row["asm_or_intrinsic_b64"]).decode())
        constraints = ir_string(base64.b64decode(row["constraints_b64"]).decode())
        qualifier = "sideeffect " if row["side_effect"] == "1" else ""
        arguments = ", ".join(f"{type_} %a{index}" for index, type_ in enumerate(types))
        call_arguments = ", ".join(
            f"ptr elementtype(i{width}) %a0" if type_ == "ptr" else
            f"{type_} %a{index}" for index, type_ in enumerate(types))
        if row["lowering"] == "kop_current_task":
            call_arguments = "ptr @current_task"
        call = (f"  %result = call {result_type} asm {qualifier}\"{asm}\", "
                f"\"{constraints}\"({call_arguments})") if result_type != "void" else (
                f"  call void asm {qualifier}\"{asm}\", \"{constraints}\"({call_arguments})")
        if result_type == "void":
            ret = "  ret i64 0"
        elif result_type == "i8":
            ret = "  %wide = zext i8 %result to i64\n  ret i64 %wide"
        elif result_type == "i32":
            ret = "  %wide = zext i32 %result to i64\n  ret i64 %wide"
        elif result_type.startswith("{"):
            ret = f"  %old = extractvalue {result_type} %result, 1\n"
            if width == 32:
                ret += "  %wide = zext i32 %old to i64\n  ret i64 %wide"
            else:
                ret += "  ret i64 %old"
        else:
            ret = "  ret i64 %result"
        functions.append(f"define i64 @{name}({arguments}) {{\nentry:\n{call}\n{ret}\n}}")
    source = out / "ready-forms.ll"
    source.write_text('target triple = "x86_64-pc-linux-gnu"\n'
                      '@current_task = external global ptr\n\n' +
                      "\n\n".join(functions) + "\n")
    env = os.environ.copy()
    env.update(P_X86_TABLE=str(args.table.resolve()),
               P_X86_KOP_XADD64_BTF_ID=str(args.xadd_id),
               P_X86_KOP_ATOMIC64_BTF_ID=str(args.atomic_id))
    if args.atomic32_id:
        env["P_X86_KOP_ATOMIC32_BTF_ID"] = str(args.atomic32_id)
    if args.bit64_id:
        env["P_X86_KOP_BIT64_BTF_ID"] = str(args.bit64_id)
    if args.barrier_id:
        env["P_X86_KOP_COMPILER_BARRIER_BTF_ID"] = str(args.barrier_id)
    if args.tzcnt64_id:
        env["P_X86_KOP_TZCNT64_BTF_ID"] = str(args.tzcnt64_id)
    if args.load32_id:
        env["P_X86_KOP_LOAD32_BTF_ID"] = str(args.load32_id)
    if args.current_task_id:
        env["P_X86_KOP_CURRENT_TASK_BTF_ID"] = str(args.current_task_id)
    if args.cmp_mask_id:
        env["P_X86_KOP_CMP_MASK_BTF_ID"] = str(args.cmp_mask_id)
    with (out / "lower.log").open("w") as log:
        subprocess.run(["opt", "-load-pass-plugin=" + str(args.plugin.resolve()),
                        "-passes=p-x86-lower,verify", "-S", str(source),
                        "-o", str(out / "lowered.ll")], env=env,
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    with (out / "codegen.log").open("w") as log:
        subprocess.run(["llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
                        str(out / "lowered.ll"), "-o", str(out / "ready-forms.o")],
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    obj = (out / "ready-forms.o").read_bytes()
    ids = [args.xadd_id, args.atomic_id]
    if args.atomic32_id:
        ids.append(args.atomic32_id)
    if args.bit64_id:
        ids.append(args.bit64_id)
    if args.barrier_id:
        ids.append(args.barrier_id)
    if args.tzcnt64_id:
        ids.append(args.tzcnt64_id)
    if args.load32_id:
        ids.append(args.load32_id)
    if args.current_task_id:
        ids.append(args.current_task_id)
    if args.cmp_mask_id:
        ids.append(args.cmp_mask_id)
    expected = {id_: bytes((0x85, 0x40, 0, 0)) + id_.to_bytes(4, "little")
                for id_ in ids}
    counts = {id_: obj.count(code) for id_, code in expected.items()}
    print(f"ready_forms={len(rows)} xadd_calls={counts[args.xadd_id]} "
          f"atomic64_calls={counts[args.atomic_id]} "
          f"atomic32_calls={counts.get(args.atomic32_id, 0)} "
          f"bit64_calls={counts.get(args.bit64_id, 0)} "
          f"barrier_calls={counts.get(args.barrier_id, 0)}")
    if args.tzcnt64_id:
        print(f"tzcnt64_calls={counts[args.tzcnt64_id]}")
    if args.load32_id:
        print(f"load32_calls={counts[args.load32_id]}")
    if args.current_task_id:
        print(f"current_task_calls={counts[args.current_task_id]}")
    if args.cmp_mask_id:
        print(f"cmp_mask_calls={counts[args.cmp_mask_id]}")
    if len(rows) != sum(counts.values()):
        raise SystemExit("KOperation call count differs from ready forms")


if __name__ == "__main__":
    main()
