#!/usr/bin/env python3
"""Mark x86 machine forms lowered by u-machine-imports."""

import argparse
import base64
import csv
import re


def machine_kind(row, irq_pairs=False):
    if row["kind"] == "intrinsic" and row["call_kind"] == "call":
        name = base64.b64decode(row["asm_or_intrinsic_b64"]).decode()
        signature = base64.b64decode(row["signature_b64"]).decode()
        if (name == "llvm.read_register.i64" and
                signature == "i64 (metadata)"):
            return "u_preempt_rsp_context"
        if (name == "llvm.write_register.i64" and
                signature == "void (metadata, i64)"):
            return "u_preempt_rsp_context"
    if row["kind"] != "asm" or row["call_kind"] not in ("call", "callbr"):
        return None
    asm, constraints, signature = (
        base64.b64decode(row[key]).decode() for key in
        ("asm_or_intrinsic_b64", "constraints_b64", "signature_b64"))
    if (row["call_kind"] == "call" and row["side_effect"] == "1" and
            asm == "xchgq ${0:q}, $1" and signature == "ptr (ptr, ptr, ptr)" and
            constraints ==
            "=r,=*m,0,*m,~{memory},~{cc},~{dirflag},~{fpsr},~{flags}"):
        return "u_atomic_pointer_xchg64"
    if (row["call_kind"] == "call" and row["side_effect"] == "0" and
            asm == "mull %edx" and signature == "{ i64, i64 } (i64, i64)" and
            constraints == "={dx},=&{ax},1,0,~{dirflag},~{fpsr},~{flags}"):
        return "u_unsigned_mul32"
    if (irq_pairs and row["call_kind"] == "call" and
            row["side_effect"] == "1" and
            constraints == "~{memory},~{dirflag},~{fpsr},~{flags}" and
            asm in ("cli", "sti") and signature == "void ()"):
        return "u_irq_pair"
    if (irq_pairs and row["call_kind"] == "call" and
            row["side_effect"] == "1" and
            asm == "# __raw_save_flags\n\tpushf ; pop $0" and
            constraints == "=r,~{memory},~{dirflag},~{fpsr},~{flags}" and
            signature == "i64 ()"):
        return "u_irq_pair"
    if (asm == "" and signature == "void ()" and row["side_effect"] == "1" and
            constraints == "~{memory},~{dirflag},~{fpsr},~{flags}"):
        # LLVM retains the memory clobber and emits no BPF instruction.
        return "bpf_compiler_barrier"
    if (row["call_kind"] == "call" and row["side_effect"] == "0" and
            signature in ("i64 (i64, i64)", "ptr (i64, i64)") and
            constraints == "=r,i,i,~{dirflag},~{fpsr},~{flags}" and
            re.fullmatch(r'mov \$1,\$0\n1:\n\.pushsection runtime_ptr_[A-Za-z_][A-Za-z_0-9]*,'
                         r'"a"\n\t\.long 1b - \$\{2:c\} - \.\n\.popsection', asm)):
        return "u_runtime_pointer_symbol"
    if (row["call_kind"] == "call" and row["side_effect"] == "0" and
            signature in ("i32 (i32)", "i64 (i64)") and
            constraints == "=r,0,~{dirflag},~{fpsr},~{flags}" and
            re.fullmatch(r'shrl \$\$12,\$\{0:k\}\n1:\n\.pushsection '
                         r'runtime_shift_[A-Za-z_][A-Za-z_0-9]*,'
                         r'"a"\n\t\.long 1b - 1 - \.\n\.popsection', asm)):
        return "u_runtime_shift_symbol"
    if (asm == "incl %gs:$0" and signature == "void (ptr, ptr)" and
            constraints == "=*m,*m,~{dirflag},~{fpsr},~{flags}"):
        return "u_percpu_inc32_or_preempt_disable"
    if (asm == "decq %gs:$0" and signature == "void (ptr, ptr)" and
            constraints == "=*m,*m,~{dirflag},~{fpsr},~{flags}"):
        return "u_percpu_dec64"
    if (asm == "decl %gs:$0" and signature == "void (ptr, ptr)" and
            constraints == "=*m,*m,~{dirflag},~{fpsr},~{flags}" and
            row["call_kind"] == "call"):
        return "u_percpu_dec32"
    if (asm == "incq %gs:$0" and signature == "void (ptr, ptr)" and
            constraints == "=*m,*m,~{dirflag},~{fpsr},~{flags}"):
        return "u_percpu_inc64"
    if (asm == "movq $1, %gs:$0" and signature == "void (ptr, i64)" and
            constraints == "=*m,re,~{dirflag},~{fpsr},~{flags}" and
            row["call_kind"] == "call"):
        return "u_percpu_write64"
    if (asm == "movl $1, %gs:$0" and signature == "void (ptr, i32)" and
            constraints == "=*m,ri,~{dirflag},~{fpsr},~{flags}" and
            row["call_kind"] == "call"):
        return "u_percpu_write32"
    if (asm == "movw $1, %gs:$0" and signature == "void (ptr, i16)" and
            constraints == "=*m,ri,~{dirflag},~{fpsr},~{flags}" and
            row["call_kind"] == "call"):
        return "u_percpu_write16"
    if (asm == "movb $1, %gs:$0" and signature == "void (ptr, i8)" and
            constraints == "=*m,qi,~{dirflag},~{fpsr},~{flags}" and
            row["call_kind"] == "call"):
        return "u_percpu_write8"
    if (asm == "call preempt_schedule_thunk" and
            signature == "i64 (i64)" and
            constraints == "={rsp},{rsp},~{dirflag},~{fpsr},~{flags}" and
            row["side_effect"] == "1" and row["call_kind"] == "call"):
        return "u_preempt_schedule_thunk"
    if (asm == "call preempt_schedule_notrace_thunk" and
            signature == "i64 (i64)" and
            constraints == "={rsp},{rsp},~{dirflag},~{fpsr},~{flags}" and
            row["side_effect"] == "1" and row["call_kind"] == "call"):
        return "u_preempt_schedule_thunk"
    if (row["side_effect"] == "0" and row["call_kind"] == "call" and
            signature == "{ i64, i64 } (i64, i64)" and
            constraints ==
            "={ax},={rsp},{di},{rsp},~{dirflag},~{fpsr},~{flags}" and
            asm.startswith("# ALT: oldinstr\n771:\n\tcall __sw_hweight64\n") and
            ".4byte ( 4*32+23)" in asm and
            "# ALT: replacement\n774:\n\tpopcntq $2, $0\n" in asm and
            asm.endswith("775:\n.popsection\n")):
        return "u_hweight64"
    if (row["side_effect"] == "1" and row["call_kind"] == "call" and
            asm == "call __get_user_${4:c}" and
            signature == "{ ptr, i64, i64 } (ptr, i64, i64)" and
            constraints ==
            "={ax},={rdx},={rsp},0,i,{rsp},~{dirflag},~{fpsr},~{flags}"):
        return "u_get_user"
    if (row["side_effect"] == "1" and row["call_kind"] == "callbr" and
            constraints in ("=r,*m,!i,~{dirflag},~{fpsr},~{flags}",
                            "=q,*m,!i,~{dirflag},~{fpsr},~{flags}")):
        head, marker, tail = asm.partition("$1,$0\n")
        widths = {"\n1:\tmovq ": 64, "\n1:\tmovl ": 32,
                  "\n1:\tmovw ": 16, "\n1:\tmovb ": 8}
        width = widths.get(head)
        if (marker and width and signature == f"i{width} (ptr)" and
                constraints.startswith("=q" if width == 8 else "=r") and
                tail == ' .pushsection __ex_table, "aM", @progbits, 12\n'
                        ' .balign 4\n .long (1b) - .\n'
                        ' .long (${2:l}) - .\n .long 3 \n .popsection\n'):
            return "u_kernel_nofault_read"
    if (asm == "cmpxchgl $3, %gs:$2" and
            signature == "{ i8, i32 } (ptr, i32, i32, ptr)" and
            constraints ==
            "={@ccz},={ax},=*m,r,1,*m,~{memory},~{dirflag},~{fpsr},~{flags}" and
            row["call_kind"] == "call"):
        return "u_percpu_cmpxchg32"
    if (asm == "cmpxchgb $3, %gs:$2" and
            signature == "{ i8, i8 } (ptr, i8, i8, ptr)" and
            constraints ==
            "={@ccz},={ax},=*m,q,1,*m,~{memory},~{dirflag},~{fpsr},~{flags}" and
            row["call_kind"] == "call"):
        return "u_percpu_cmpxchg8"
    if (asm == "cmpxchgq $3, %gs:$2" and
            signature == "{ i8, i64 } (ptr, i64, i64, ptr)" and
            constraints ==
            "={@ccz},={ax},=*m,r,1,*m,~{memory},~{dirflag},~{fpsr},~{flags}" and
            row["call_kind"] == "call"):
        return "u_percpu_cmpxchg64"
    if (row["side_effect"] == "0" and asm == "andl $1, %gs:$0" and
            signature == "void (ptr, i32, ptr)" and
            constraints == "=*m,ri,*m,~{dirflag},~{fpsr},~{flags}"):
        return "u_percpu_and32"
    if (asm == "orl $1, %gs:$0" and
            signature == "void (ptr, i32, ptr)" and
            constraints == "=*m,ri,*m,~{dirflag},~{fpsr},~{flags}" and
            row["call_kind"] == "call"):
        return "u_percpu_or32"
    if (asm == "orw $1, %gs:$0" and
            signature == "void (ptr, i16, ptr)" and
            constraints == "=*m,ri,*m,~{dirflag},~{fpsr},~{flags}" and
            row["call_kind"] == "call"):
        return "u_percpu_or16"
    if (asm == "addq $1, %gs:$0" and signature == "void (ptr, i64, ptr)" and
            constraints == "=*m,re,*m,~{dirflag},~{fpsr},~{flags}" and
            row["call_kind"] == "call"):
        return "u_percpu_add64"
    if (row["side_effect"] == "0" and asm == "addl $1, %gs:$0" and
            signature == "void (ptr, i32, ptr)" and
            constraints == "=*m,ri,*m,~{dirflag},~{fpsr},~{flags}" and
            row["call_kind"] == "call"):
        return "u_percpu_add32"
    if (row["side_effect"] == "1" and asm == "decl %gs:$0" and
            signature == "i8 (ptr, ptr)" and
            constraints ==
            "=*m,={@cce},*m,~{memory},~{dirflag},~{fpsr},~{flags}"):
        return "u_preempt_enable_if_preempt_count"
    if (row["side_effect"] == "1" and row["call_kind"] == "callbr" and
            signature == "void (i16, i32, ptr)" and
            constraints == "i,i,i,!i,!i,~{dirflag},~{fpsr},~{flags}" and
            asm.startswith("# ALT: oldinstr\n771:\n\t# ALT: oldinstr\n771:\n\tjmp 6f\n") and
            ".4byte ( 3*32+21)" in asm and ".4byte ${0:c}" in asm and
            "# ALT: replacement\n774:\n\tjmp ${4:l}\n" in asm and
            "testb $1, ${2:a}\n jnz ${3:l}\n jmp ${4:l}" in asm):
        return "u_alternative_branch"
    if row["call_kind"] != "call":
        return None
    if (row["side_effect"] in ("0", "1") and asm == "movq %gs:$1, $0" and
            constraints == "=r,*m,~{dirflag},~{fpsr},~{flags}" and
            signature == "i64 (ptr)"):
        return "u_percpu_read64"
    if (asm == "movl %gs:$1, $0" and signature == "i32 (ptr)" and
            row["side_effect"] in ("0", "1") and
            constraints == "=r,*m,~{dirflag},~{fpsr},~{flags}"):
        return "u_percpu_read32"
    if (row["side_effect"] in ("0", "1") and asm == "movw %gs:$1, $0" and
            constraints == "=r,*m,~{dirflag},~{fpsr},~{flags}" and
            signature == "i16 (ptr)"):
        return "u_percpu_read16"
    if (asm == "movb %gs:$1, $0" and signature == "i8 (ptr)" and
            row["side_effect"] in ("0", "1") and
            constraints == "=q,*m,~{dirflag},~{fpsr},~{flags}"):
        return "u_percpu_read8"
    if row["side_effect"] != "1":
        return None
    if (signature == "i64 (i32, i64, i64)" and
            constraints == "=r,i,i,i,~{dirflag},~{fpsr},~{flags}" and
            asm.startswith("# ALT: oldinstr\n771:\n\tmovq $2,$0\n") and
            "# ALT: replacement\n774:\n\tmovq $3,$0\n" in asm and
            ".altinstructions" in asm and
            (feature := re.search(r"\.4byte \((\d+)\*32\+\s*(\d+)\)", asm)) and
            int(feature[1]) <= 255 and int(feature[2]) < 32):
        return "u_alternative_move"
    if signature != "{ i64, i64 } ()":
        return None
    if asm == "rdtsc" and constraints == "={ax},={dx},~{dirflag},~{fpsr},~{flags}":
        return "u_tsc_unordered"
    if (constraints == "={ax},={dx},~{ecx},~{dirflag},~{fpsr},~{flags}" and
            asm.startswith("# ALT: oldinstr\n771:\n\t# ALT: oldinstr") and
            "\n\trdtsc\n" in asm and "\n\tlfence; rdtsc\n" in asm and
            "\n\trdtscp\n" in asm and ".altinstructions" in asm):
        return "u_tsc_ordered"
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--irq-pairs", action="store_true")
    args = parser.parse_args()
    with open(args.input) as source, open(args.output, "w", newline="") as target:
        reader = csv.DictReader(source, delimiter="\t")
        writer = csv.DictWriter(target, fieldnames=reader.fieldnames,
                                delimiter="\t", lineterminator="\n")
        writer.writeheader()
        changed = 0
        for row in reader:
            kind = machine_kind(row, args.irq_pairs)
            if kind:
                row["lowering"] = kind
                changed += 1
            writer.writerow(row)
    print(f"machine forms={changed}")


if __name__ == "__main__":
    main()
