#!/usr/bin/env python3
"""Turn the measured x86 asm inventory into KOperation candidates and C proof data.

Only `ready` rows may be lowered to KOperation calls. Other rows remain visible
as missing semantics; classification alone never makes an operation executable.
"""
import argparse
import base64
import collections
import csv
import hashlib
import pathlib
import re


XADD64_SEMANTIC = "kop-xadd64-v1:seqcst:old=atomic_fetch_add_u64(ptr,delta)"
XADD64_NATIVE = bytes.fromhex("48 89 f0 f0 48 0f c1 07")
ATOMIC64 = (
    ("xchg", 1, "old=atomic_exchange_u64(ptr,value)", "48 89 f0 48 87 07"),
    ("cmpxchg", 2, "old=atomic_cmpxchg_u64(ptr,expected,value)",
     "48 89 d0 f0 48 0f b1 37"),
    ("add", 3, "old=atomic_fetch_add_u64(ptr,value)", "48 89 f0 f0 48 0f c1 07"),
    ("inc", 4, "old=atomic_fetch_add_u64(ptr,1)",
     "48 c7 c0 01 00 00 00 f0 48 0f c1 07"),
    ("dec", 5, "old=atomic_fetch_add_u64(ptr,-1)",
     "48 c7 c0 ff ff ff ff f0 48 0f c1 07"),
    ("and", 6, "atomic_and_u64(ptr,value);return=0", "f0 48 21 37 31 c0"),
    ("or", 7, "atomic_or_u64(ptr,value);return=0", "f0 48 09 37 31 c0"),
)
ATOMIC32 = (
    ("xchg", 1, "old=atomic_exchange_u32(ptr,value)", "89 f0 87 07"),
    ("cmpxchg", 2, "old=atomic_cmpxchg_u32(ptr,expected,value)",
     "89 d0 f0 0f b1 37"),
    ("add", 3, "old=atomic_fetch_add_u32(ptr,value)", "89 f0 f0 0f c1 07"),
    ("inc", 4, "old=atomic_fetch_add_u32(ptr,1)",
     "b8 01 00 00 00 f0 0f c1 07"),
    ("dec", 5, "old=atomic_fetch_add_u32(ptr,-1)",
     "b8 ff ff ff ff f0 0f c1 07"),
    ("and", 6, "atomic_and_u32(ptr,value);return=0", "f0 21 37 31 c0"),
    ("or", 7, "atomic_or_u32(ptr,value);return=0", "f0 09 37 31 c0"),
)
BIT64 = (
    ("test", 1, "old=bit_load_u64(base,index)",
     "48 0f a3 37 0f 92 c0 0f b6 c0 31 d2 31 c9"),
    ("set", 2, "old=atomic_bit_set_u64(base,index)",
     "f0 48 0f ab 37 0f 92 c0 0f b6 c0 31 d2 31 c9"),
    ("reset", 3, "old=atomic_bit_reset_u64(base,index)",
     "f0 48 0f b3 37 0f 92 c0 0f b6 c0 31 d2 31 c9"),
    ("reset_nolock", 4, "non_atomic_bit_reset_u64(base,index)",
     "48 0f b3 37 31 c0 31 d2 31 c9"),
    ("set_nolock", 5, "non_atomic_bit_set_u64(base,index)",
     "48 0f ab 37 31 c0 31 d2 31 c9"),
)
COMPILER_BARRIER_SEMANTIC = "kop-compiler-barrier-v1:compile-order-only"
COMPILER_BARRIER_NATIVE = bytes.fromhex("31 c0")
PAUSE_SEMANTIC = "kop-pause-v1:no-architectural-state-change;spin-wait-hint"
PAUSE_NATIVE = bytes.fromhex("f3 90 31 c0")
TZCNT64_SEMANTIC = "kop-tzcnt64-v1:zero=64;otherwise=trailing-zero-count-u64"
TZCNT64_NATIVE = bytes.fromhex("f3 48 0f bc c7")
LOAD32_SEMANTIC = "kop-load32-v1:value=load-u32(ptr)"
LOAD32_NATIVE = bytes.fromhex("8b 07")
CURRENT_TASK_SEMANTIC = "kop-current-task-v1:trusted-task-ptr=get-current-task-btf()"
CURRENT_TASK_NATIVE_PREFIX = bytes.fromhex("65 48 8b 04 25")
CMP_MASK_SEMANTIC = {
    32: "kop-cmp-mask32-v1:result=-1-if-unsigned-right-less-than-left-else-0",
    64: "kop-cmp-mask64-v1:result=-1-if-unsigned-right-less-than-left-else-0",
}
CMP_MASK_NATIVE = {
    32: bytes.fromhex("39 fe 48 19 c0"),
    64: bytes.fromhex("48 39 fe 48 19 c0"),
}


def operation(row):
    if row["kind"] != "asm":
        return "outside", "not_inline_asm"
    asm = base64.b64decode(row["asm_or_intrinsic_b64"]).decode(errors="replace")
    signature = base64.b64decode(row["signature_b64"]).decode(errors="replace")
    text = asm.lower()
    if (row.get("side_effect") == "0" and row.get("call_kind") == "call" and
            base64.b64decode(row["constraints_b64"]) ==
            b"=r,r,0,~{dirflag},~{fpsr},~{flags}"):
        scans = {
            ("bsfl $1,$0", "i32 (i32, i32)"): "bit_scan32_first",
            ("bsrl $1,$0", "i32 (i32, i32)"): "bit_scan32_last",
            ("bsrq $1,${0:q}", "i32 (i64, i32)"): "bit_scan64_last",
        }
        if (asm, signature) in scans:
            return scans[(asm, signature)], "ready"
    if (asm == "bsr $1,$0" and signature == "i64 (i64)" and
            row.get("side_effect") == "0" and row.get("call_kind") == "call" and
            base64.b64decode(row["constraints_b64"]) ==
            b"=r,r,~{dirflag},~{fpsr},~{flags}"):
        return "bit_scan64_last_simple", "ready"
    if (asm == "bsfl $1,$0" and signature == "i32 (i32)" and
            row.get("side_effect") == "0" and row.get("call_kind") == "call" and
            base64.b64decode(row["constraints_b64"]) ==
            b"=r,r,~{dirflag},~{fpsr},~{flags}"):
        return "bit_scan32_first_simple", "ready"
    # Prefetch alternatives only change cache state. All reachable machine
    # paths are hints, so dropping the call preserves architectural state.
    if (row.get("side_effect") == "1" and row.get("call_kind") == "call" and
            signature == "void (i32, ptr)" and
            base64.b64decode(row["constraints_b64"]) ==
            b"i,*m,~{dirflag},~{fpsr},~{flags}" and
            asm.startswith("# ALT: oldinstr\n") and
            asm.count("prefetcht0 $1") == 1 and
            asm.count("prefetchw $1") == 1):
        instructions = [line.strip() for line in asm.splitlines()
                        if line.strip() and not line.lstrip().startswith(("#", "."))
                        and not re.match(r"^[0-9]+:", line.strip())]
        if instructions == ["prefetcht0 $1", "prefetchw $1"]:
            return "prefetch_hint", "ready"
    # The x86 clear-pages alternative has three implementations with one
    # architectural effect: zeroing the destination page range.
    if (row.get("side_effect") == "1" and row.get("call_kind") == "call" and
            signature == "{ i64, ptr, i64 } (i32, i64, ptr, i64)" and
            base64.b64decode(row["constraints_b64"]) ==
            b"={cx},={di},={rsp},{ax},0,1,{rsp},~{cc},~{memory},~{dirflag},~{fpsr},~{flags}" and
            asm.startswith("# ALT: oldinstr\n") and
            asm.count("call __clear_pages_unrolled") == 1):
        instructions = []
        for line in asm.splitlines():
            line = re.sub(r"^[0-9]+:\s*", "", line.strip())
            if line and not line.startswith(("#", ".")):
                instructions.append(line)
        if instructions == ["call __clear_pages_unrolled",
                            "shrq $$3, %rcx; rep stosq", "rep stosb"]:
            return "clear_page4k", "ready"
    if "__bug_table" in asm:
        return ("bug_trap" if "ud2" in text else "bug_record",
                "callsite_flags_needed")
    if asm == "tzcnt $1,$0" and signature == "i64 (i64)":
        return "tzcnt64", "ready"
    # x86 `mull` writes zero-extended EDX:EAX from the low 32 bits of both
    # operands. A 64-bit IR multiply retains the complete 32x32 product.
    if (asm == "mull %edx" and signature == "{ i64, i64 } (i64, i64)" and
            row.get("side_effect") == "0" and row.get("call_kind") == "call" and
            base64.b64decode(row["constraints_b64"]) ==
            b"={dx},=&{ax},1,0,~{dirflag},~{fpsr},~{flags}"):
        return "mul32_wide", "ready"
    if asm == "movl $1,$0" and signature == "i32 (ptr)" and \
            base64.b64decode(row["constraints_b64"]) == \
            b"=r,*m,~{memory},~{dirflag},~{fpsr},~{flags}":
        return "load32", "ready"
    if asm == "movq %gs:${1:a}, $0" and signature == "i64 (ptr)" and \
            base64.b64decode(row["constraints_b64"]) == \
            b"=r,i,~{dirflag},~{fpsr},~{flags}":
        return "current_task", "ready"
    if asm == "cmp $1,$2; sbb $0,$0" and signature in \
            ("i64 (i32, i32)", "i64 (i64, i64)") and \
            base64.b64decode(row["constraints_b64"]) == \
            b"=r,ir,r,~{cc},~{dirflag},~{fpsr},~{flags}":
        return "compare_mask" + ("32" if "i32" in signature else "64"), "ready"
    if (asm == "cmp $1,$0\n\tcmova $1,$0" and
            signature == "ptr (i64, ptr)" and
            row.get("side_effect") == "0" and row.get("call_kind") == "call" and
            base64.b64decode(row["constraints_b64"]) ==
            b"=r,r,0,~{dirflag},~{fpsr},~{flags}"):
        return "unsigned_pointer_clamp", "ready"
    if asm == "pause" and signature == "void ()" and \
            base64.b64decode(row["constraints_b64"]) == \
            b"~{memory},~{dirflag},~{fpsr},~{flags}":
        return "pause", "ready"
    if (asm == " ud2 " and signature == "void ()" and
            row.get("side_effect") == "1" and row.get("call_kind") == "call" and
            base64.b64decode(row["constraints_b64"]) ==
            b"~{dirflag},~{fpsr},~{flags}"):
        return "fatal_bug", "ready"
    if (asm == "rdpkru" and signature == "{ i32, i32 } (i32)" and
            row.get("side_effect") == "1" and row.get("call_kind") == "call" and
            base64.b64decode(row["constraints_b64"]) ==
            b"={ax},={dx},{cx},~{dirflag},~{fpsr},~{flags}"):
        return "pkru_read", "ready"
    if (asm == '1: fwait\n2:\n .pushsection __ex_table, "aM", @progbits, 12\n'
               ' .balign 4\n .long (1b) - .\n .long (2b) - .\n'
               ' .long 1 \n .popsection\n' and
            signature == "void ()" and row.get("side_effect") == "1" and
            row.get("call_kind") == "call" and
            base64.b64decode(row["constraints_b64"]) ==
            b"~{dirflag},~{fpsr},~{flags}"):
        return "fpu_wait", "ready"
    # EX_TYPE_DEFAULT transfers control to the fixup label when the scalar
    # kernel read faults. The BPF kernel probe-read helper has the same
    # success/error split and copies the scalar without dereferencing it in BPF.
    nofault_suffix = ('\n .pushsection __ex_table, "aM", @progbits, 12\n'
                      ' .balign 4\n .long (1b) - .\n'
                      ' .long (${2:l}) - .\n .long 3 \n .popsection\n')
    for width, mnemonic, output in ((8, 'b', '=q'), (16, 'w', '=r'),
                                     (32, 'l', '=r'), (64, 'q', '=r')):
        if (asm == '\n1:\tmov' + mnemonic + ' $1,$0' + nofault_suffix and
                signature == f'i{width} (ptr)' and row.get('side_effect') == '1' and
                row.get('call_kind') == 'callbr' and
                base64.b64decode(row['constraints_b64']) ==
                (output + ',*m,!i,~{dirflag},~{fpsr},~{flags}').encode()):
            return 'nofault_scalar_load', 'ready'
    if (asm == '# ALT: oldinstr\n771:\n\t# ALT: oldinstr\n771:\n\trdtsc\n'
               '772:\n# ALT: padding\n'
               '.skip -(((775f-774f)-(772b-771b)) > 0) * ((775f-774f)-(772b-771b)),0x90\n'
               '773:\n.pushsection .altinstructions, "aM", @progbits, 14\n'
               ' .long 771b - .\n .long 774f - .\n .4byte (20*32+ 2)\n'
               ' .byte 773b-771b\n .byte 775f-774f\n.popsection\n'
               '.pushsection .altinstr_replacement, "ax"\n'
               '912: .pushsection .discard.annotate_data, "M", @progbits, 8; '
               '.long 912b - ., 1; .popsection\n'
               '# ALT: replacement\n774:\n\tlfence; rdtsc\n775:\n.popsection\n\n'
               '772:\n# ALT: padding\n'
               '.skip -(((775f-774f)-(772b-771b)) > 0) * ((775f-774f)-(772b-771b)),0x90\n'
               '773:\n.pushsection .altinstructions, "aM", @progbits, 14\n'
               ' .long 771b - .\n .long 774f - .\n .4byte ( 1*32+27)\n'
               ' .byte 773b-771b\n .byte 775f-774f\n.popsection\n'
               '.pushsection .altinstr_replacement, "ax"\n'
               '912: .pushsection .discard.annotate_data, "M", @progbits, 8; '
               '.long 912b - ., 1; .popsection\n'
               '# ALT: replacement\n774:\n\trdtscp\n775:\n.popsection\n' and
            signature == "{ i64, i64 } ()" and row.get("side_effect") == "1" and
            row.get("call_kind") == "call" and
            base64.b64decode(row["constraints_b64"]) ==
            b"={ax},={dx},~{ecx},~{dirflag},~{fpsr},~{flags}"):
        return "tsc_ordered_pair", "ready"
    # EX_TYPE_ZEROPAD retains bytes before a faulting page boundary and
    # supplies zero for the unavailable suffix of the word.
    if (asm == '1:\tmov $1, $0\n2:\n .pushsection __ex_table, "aM", @progbits, 12\n'
               ' .balign 4\n .long (1b) - .\n .long (2b) - .\n'
               ' .long 20 \n .popsection\n' and
            signature == "i64 (ptr)" and row.get("side_effect") == "1" and
            row.get("call_kind") == "call" and
            base64.b64decode(row["constraints_b64"]) ==
            b"=r,*m,~{dirflag},~{fpsr},~{flags}"):
        return "zeropad_load64", "ready"
    if (signature == "void (ptr, i32, ptr)" and
            row.get("side_effect") == "1" and row.get("call_kind") == "call"):
        prefix = ('.pushsection .smp_locks,"a"\n.balign 4\n'
                  '.long 671f - .\n.popsection\n671:\n\tlock ')
        constraints = base64.b64decode(row["constraints_b64"])
        if (asm == prefix + "orb ${1:b},$0" and constraints ==
                b"=*m,iq,*m,~{memory},~{dirflag},~{fpsr},~{flags}"):
            return "atomic_or8", "ready"
        if (asm == prefix + "andb ${1:b},$0" and constraints ==
                b"=*m,iq,*m,~{dirflag},~{fpsr},~{flags}"):
            return "atomic_and8", "ready"
    if (asm == "inb ${1:w}, ${0:b}" and signature == "i8 (i16)" and
            row.get("side_effect") == "1" and row.get("call_kind") == "call" and
            base64.b64decode(row["constraints_b64"]) ==
            b"={ax},N{dx},~{dirflag},~{fpsr},~{flags}"):
        return "io_port_read8", "ready"
    if (asm == "outb ${0:b}, ${1:w}" and signature == "void (i8, i16)" and
            row.get("side_effect") == "1" and row.get("call_kind") == "call" and
            base64.b64decode(row["constraints_b64"]) ==
            b"{ax},N{dx},~{dirflag},~{fpsr},~{flags}"):
        return "io_port_write8", "ready"
    if (asm == "lock addl $$0,-4(%rsp)" and signature == "void ()" and
            row.get("side_effect") == "1" and row.get("call_kind") == "call" and
            base64.b64decode(row["constraints_b64"]) ==
            b"~{memory},~{cc},~{dirflag},~{fpsr},~{flags}"):
        return "full_barrier", "ready"
    if (asm == "mfence" and signature == "void ()" and
            row.get("side_effect") == "1" and row.get("call_kind") == "call" and
            base64.b64decode(row["constraints_b64"]) ==
            b"~{memory},~{dirflag},~{fpsr},~{flags}"):
        return "full_barrier", "ready"
    if row["family"] == "barriers":
        return ("compiler_barrier", "ready") if not asm and signature == "void ()" else \
            ("memory_barrier", "memory_order_proof_needed")
    if re.fullmatch(r"\s*btrq\s+\$1,\s*\$0", text) and signature == "void (ptr, i64)":
        return "bit64_reset_nolock", "ready"
    if re.fullmatch(r"\s*btsq\s+\$1,\s*\$0", text) and signature == "void (ptr, i64)":
        return "bit64_set_nolock", "ready"
    if row["lowering"] in ("bit_test", "atomic_bit_update"):
        if "btq" in text and signature == "i8 (ptr, i64)":
            return "bit64_test", "ready"
        if "btsq" in text and signature in ("void (ptr, i64)",
                                             "i8 (ptr, i64, ptr)"):
            return "bit64_set", "ready"
        if "btrq" in text and signature in ("void (ptr, i64)",
                                             "i8 (ptr, i64, ptr)"):
            return "bit64_reset", "ready"
    if (asm == '.pushsection .smp_locks,"a"\n.balign 4\n'
               '.long 671f - .\n.popsection\n671:\n\tlock btsl $2, $0' and
            signature == "i8 (ptr, i32, ptr)" and
            row.get("side_effect") == "1" and row.get("call_kind") == "call" and
            base64.b64decode(row["constraints_b64"]) ==
            b"=*m,={@ccc},I,*m,~{memory},~{dirflag},~{fpsr},~{flags}"):
        return "bit32_set", "ready"
    if (asm == "xchgw ${0:w}, $1" and
            signature == "i16 (ptr, i16, ptr)" and
            row.get("side_effect") == "1" and row.get("call_kind") == "call" and
            base64.b64decode(row["constraints_b64"]) ==
            b"=r,=*m,0,*m,~{memory},~{cc},~{dirflag},~{fpsr},~{flags}"):
        return "atomic_xchg16", "ready"
    if row["lowering"] == "atomic_xadd64" and signature == "i64 (ptr, i64, ptr)":
        return "atomic_fetch_add64", "ready"
    match = re.search(r"\b(?:lock\s+)?(cmpxchg|xchg|xadd|add|sub|inc|dec|and|or|xor)([blq])\b", text)
    if match and ("lock" in text or match.group(1) == "xchg"):
        name, suffix = match.groups()
        width = {"b": 8, "l": 32, "q": 64}[suffix]
        semantic = f"atomic_{name}{width}"
        ready64 = {
            "atomic_xchg64": signature == "i64 (ptr, i64, ptr)",
            "atomic_cmpxchg64": signature == "{ i8, i64 } (ptr, i64, ptr, i64)",
            "atomic_add64": signature in ("void (ptr, i64, ptr)",
                                           "i8 (ptr, i64, ptr)"),
            "atomic_sub64": signature in ("void (ptr, i64, ptr)",
                                           "i8 (ptr, i64, ptr)"),
            "atomic_and64": signature == "void (ptr, i64, ptr)",
            "atomic_or64": signature == "void (ptr, i64, ptr)",
            "atomic_inc64": signature == "void (ptr, ptr)",
            "atomic_dec64": signature == "void (ptr, ptr)",
        }
        ready32 = {
            "atomic_xchg32": signature == "i32 (ptr, i32, ptr)",
            "atomic_cmpxchg32": signature in ("i32 (ptr, i32, i32, ptr)",
                                               "{ i8, i32 } (ptr, i32, ptr, i32)"),
            "atomic_xadd32": signature == "i32 (ptr, i32, ptr)",
            "atomic_add32": signature == "void (ptr, i32, ptr)",
            "atomic_sub32": signature in ("void (ptr, i32, ptr)",
                                           "i8 (ptr, i32, ptr)"),
            "atomic_and32": signature == "void (ptr, i32, ptr)",
            "atomic_or32": signature == "void (ptr, i32, ptr)",
            "atomic_inc32": signature == "void (ptr, ptr)",
            "atomic_dec32": signature in ("void (ptr, ptr)", "i8 (ptr, ptr)"),
        }
        return semantic, "ready" if ready64.get(semantic, False) or \
            ready32.get(semantic, False) else "descriptor_needed"
    if re.search(r"\b(?:mfence|sfence|lfence)\b", text):
        return "memory_barrier", "memory_order_proof_needed"
    if row["family"] == "current" or text == "movq %gs:${1:a}, $0":
        return "current_task", "typed_pointer_proof_needed"
    if row["family"] == "percpu" or "%gs" in text or "%fs" in text:
        return "percpu_access", "typed_pointer_proof_needed"
    return "outside", "other_assembly"


def c_bytes(data):
    return ", ".join(f"0x{byte:02x}" for byte in data)


def emit_header(path):
    digest = hashlib.sha256(XADD64_SEMANTIC.encode()).digest()
    path.write_text(
        "/* SPDX-License-Identifier: GPL-2.0-only */\n"
        "/* Generated by tools/componentizer/plan/koperation_generate.py. */\n"
        f"/* {XADD64_SEMANTIC} */\n"
        f"#define EBPFOS_KOP_XADD64_SEMANTIC_SHA256 {{ {c_bytes(digest)} }}\n"
        f"#define EBPFOS_KOP_XADD64_NATIVE_BYTES {{ {c_bytes(XADD64_NATIVE)} }}\n"
        "#define EBPFOS_KOP_XADD64_PROOF0 BPF_MOV64_REG(BPF_REG_0, BPF_REG_2)\n"
        "#define EBPFOS_KOP_XADD64_PROOF1 BPF_ATOMIC_OP(BPF_DW, BPF_ADD | BPF_FETCH, "
        "BPF_REG_1, BPF_REG_0, 0)\n")


def emit_atomic_header(path, bits):
    specs = ATOMIC64 if bits == 64 else ATOMIC32
    family = f"atomic{bits}"
    lines = ["/* SPDX-License-Identifier: GPL-2.0-only */",
             "/* Generated by tools/componentizer/plan/koperation_generate.py. */",
             f"enum ebpfos_kop_{family}_op {{",
             *[f"\tEBPFOS_KOP_{family.upper()}_{name.upper()} = {code},"
               for name, code, _, _ in specs],
             "};",
             f"struct ebpfos_kop_{family}_spec {{",
             "\tu8 op;",
             "\tu8 native_len;",
             "\tu8 native[12];",
             "\tu8 semantic_sha256[SHA256_DIGEST_SIZE];",
             "};",
             f"static const struct ebpfos_kop_{family}_spec ebpfos_kop_{family}_specs[] = {{"]
    for name, code, meaning, hex_bytes in specs:
        semantic = f"kop-{family}-v1:{name}:seqcst:{meaning}"
        native = bytes.fromhex(hex_bytes)
        lines += [f"\t/* {semantic} */", "\t{",
                  f"\t\t.op = {code}, .native_len = {len(native)},",
                  f"\t\t.native = {{ {c_bytes(native)} }},",
                  f"\t\t.semantic_sha256 = {{ {c_bytes(hashlib.sha256(semantic.encode()).digest())} }},",
                  "\t},"]
    lines.append("};")
    path.write_text("\n".join(lines) + "\n")


def emit_bit64_header(path):
    lines = ["/* SPDX-License-Identifier: GPL-2.0-only */",
             "/* Generated by tools/componentizer/plan/koperation_generate.py. */",
             "enum ebpfos_kop_bit64_op {",
             *[f"\tEBPFOS_KOP_BIT64_{name.upper()} = {code},"
               for name, code, _, _ in BIT64],
             "};",
             "struct ebpfos_kop_bit64_spec {",
             "\tu8 op;",
             "\tu8 native_len;",
             "\tu8 native[15];",
             "\tu8 semantic_sha256[SHA256_DIGEST_SIZE];",
             "};",
             "static const struct ebpfos_kop_bit64_spec ebpfos_kop_bit64_specs[] = {"]
    for name, code, meaning, hex_bytes in BIT64:
        semantic = f"kop-bit64-v1:{name}:{meaning}"
        native = bytes.fromhex(hex_bytes)
        lines += [f"\t/* {semantic} */", "\t{",
                  f"\t\t.op = {code}, .native_len = {len(native)},",
                  f"\t\t.native = {{ {c_bytes(native)} }},",
                  f"\t\t.semantic_sha256 = {{ {c_bytes(hashlib.sha256(semantic.encode()).digest())} }},",
                  "\t},"]
    lines.append("};")
    path.write_text("\n".join(lines) + "\n")


def emit_compiler_barrier_header(path):
    digest = hashlib.sha256(COMPILER_BARRIER_SEMANTIC.encode()).digest()
    pause_digest = hashlib.sha256(PAUSE_SEMANTIC.encode()).digest()
    path.write_text(
        "/* SPDX-License-Identifier: GPL-2.0-only */\n"
        "/* Generated by tools/componentizer/plan/koperation_generate.py. */\n"
        f"/* {COMPILER_BARRIER_SEMANTIC} */\n"
        f"#define EBPFOS_KOP_COMPILER_BARRIER_SEMANTIC_SHA256 {{ {c_bytes(digest)} }}\n"
        f"#define EBPFOS_KOP_COMPILER_BARRIER_NATIVE_BYTES {{ {c_bytes(COMPILER_BARRIER_NATIVE)} }}\n"
        f"/* {PAUSE_SEMANTIC} */\n"
        f"#define EBPFOS_KOP_PAUSE_SEMANTIC_SHA256 {{ {c_bytes(pause_digest)} }}\n"
        f"#define EBPFOS_KOP_PAUSE_NATIVE_BYTES {{ {c_bytes(PAUSE_NATIVE)} }}\n")


def emit_tzcnt64_header(path):
    digest = hashlib.sha256(TZCNT64_SEMANTIC.encode()).digest()
    path.write_text(
        "/* SPDX-License-Identifier: GPL-2.0-only */\n"
        "/* Generated by tools/componentizer/plan/koperation_generate.py. */\n"
        f"/* {TZCNT64_SEMANTIC} */\n"
        f"#define EBPFOS_KOP_TZCNT64_SEMANTIC_SHA256 {{ {c_bytes(digest)} }}\n"
        f"#define EBPFOS_KOP_TZCNT64_NATIVE_BYTES {{ {c_bytes(TZCNT64_NATIVE)} }}\n")


def emit_load32_header(path):
    digest = hashlib.sha256(LOAD32_SEMANTIC.encode()).digest()
    path.write_text(
        "/* SPDX-License-Identifier: GPL-2.0-only */\n"
        "/* Generated by tools/componentizer/plan/koperation_generate.py. */\n"
        f"/* {LOAD32_SEMANTIC} */\n"
        f"#define EBPFOS_KOP_LOAD32_SEMANTIC_SHA256 {{ {c_bytes(digest)} }}\n"
        f"#define EBPFOS_KOP_LOAD32_NATIVE_BYTES {{ {c_bytes(LOAD32_NATIVE)} }}\n")


def emit_current_task_header(path):
    digest = hashlib.sha256(CURRENT_TASK_SEMANTIC.encode()).digest()
    path.write_text(
        "/* SPDX-License-Identifier: GPL-2.0-only */\n"
        "/* Generated by tools/componentizer/plan/koperation_generate.py. */\n"
        f"/* {CURRENT_TASK_SEMANTIC} */\n"
        f"#define EBPFOS_KOP_CURRENT_TASK_SEMANTIC_SHA256 {{ {c_bytes(digest)} }}\n"
        f"#define EBPFOS_KOP_CURRENT_TASK_NATIVE_PREFIX {{ {c_bytes(CURRENT_TASK_NATIVE_PREFIX)} }}\n")


def emit_cmp_mask_header(path):
    lines = ["/* SPDX-License-Identifier: GPL-2.0-only */",
             "/* Generated by tools/componentizer/plan/koperation_generate.py. */"]
    for width in (32, 64):
        digest = hashlib.sha256(CMP_MASK_SEMANTIC[width].encode()).digest()
        lines.extend((f"/* {CMP_MASK_SEMANTIC[width]} */",
                      f"#define EBPFOS_KOP_CMP_MASK{width}_SEMANTIC_SHA256 {{ {c_bytes(digest)} }}",
                      f"#define EBPFOS_KOP_CMP_MASK{width}_NATIVE_BYTES {{ {c_bytes(CMP_MASK_NATIVE[width])} }}"))
    path.write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--header", type=pathlib.Path)
    parser.add_argument("--atomic64-header", type=pathlib.Path)
    parser.add_argument("--atomic32-header", type=pathlib.Path)
    parser.add_argument("--bit64-header", type=pathlib.Path)
    parser.add_argument("--compiler-barrier-header", type=pathlib.Path)
    parser.add_argument("--tzcnt64-header", type=pathlib.Path)
    parser.add_argument("--load32-header", type=pathlib.Path)
    parser.add_argument("--current-task-header", type=pathlib.Path)
    parser.add_argument("--cmp-mask-header", type=pathlib.Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with args.table.open() as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    totals = collections.Counter()
    with (args.out / "candidates.tsv").open("w") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(("form_id", "semantic_class", "status", "sites", "components"))
        for row in rows:
            semantic, status = operation(row)
            if semantic == "outside":
                continue
            writer.writerow((row["id"], semantic, status, row["sites"], row["components"]))
            totals[(semantic, status)] += 1
    with (args.out / "classes.tsv").open("w") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(("semantic_class", "status", "distinct_forms"))
        writer.writerows((name, status, count) for (name, status), count in
                         sorted(totals.items()))
    # Preserve generic IR rules; only `ready` KOperation rows gain a
    # descriptor-backed call. Other inline asm stays visible as a stop.
    with (args.out / "lowering-table.tsv").open("w") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        for row in rows:
            row = row.copy()
            semantic, status = operation(row)
            if row["kind"] == "asm" and row["lowering"] not in (
                    "annotation_nop", "user_get_import", "user_put_import"):
                ready_rules = {
                    "atomic_fetch_add64": "kop_xadd64",
                    "atomic_xchg64": "kop_atomic64_xchg",
                    "atomic_cmpxchg64": "kop_atomic64_cmpxchg_flag",
                    "atomic_add64": "kop_atomic64_add",
                    "atomic_sub64": "kop_atomic64_sub",
                    "atomic_and64": "kop_atomic64_and",
                    "atomic_or64": "kop_atomic64_or",
                    "atomic_inc64": "kop_atomic64_inc",
                    "atomic_dec64": "kop_atomic64_dec",
                    "atomic_xchg32": "kop_atomic32_xchg",
                    "atomic_cmpxchg32": ("kop_atomic32_cmpxchg_flag" if
                                         base64.b64decode(row["signature_b64"]).startswith(b"{")
                                         else "kop_atomic32_cmpxchg_old"),
                    "atomic_xadd32": "kop_atomic32_add",
                    "atomic_add32": "kop_atomic32_add",
                    "atomic_sub32": "kop_atomic32_sub",
                    "atomic_and32": "kop_atomic32_and",
                    "atomic_or32": "kop_atomic32_or",
                    "atomic_inc32": "kop_atomic32_inc",
                    "atomic_dec32": "kop_atomic32_dec",
                    "bit64_test": "kop_bit64_test",
                    "bit64_set": "kop_bit64_set",
                    "bit64_reset": "kop_bit64_reset",
                    "bit64_reset_nolock": "kop_bit64_reset_nolock",
                    "bit64_set_nolock": "kop_bit64_set_nolock",
                    "bit32_set": "ir_bit32_set",
                    "atomic_xchg16": "effect_atomic_xchg16",
                    "compiler_barrier": "kop_compiler_barrier",
                    "pause": "kop_pause",
                    "fatal_bug": "effect_fatal_bug",
                    "pkru_read": "effect_pkru_read",
                    "fpu_wait": "effect_fpu_wait",
                    "nofault_scalar_load": "ir_nofault_scalar_load",
                    "tsc_ordered_pair": "effect_tsc_ordered_pair",
                    "zeropad_load64": "ir_zeropad_load64",
                    "full_barrier": "effect_mb",
                    "atomic_or8": "effect_atomic_or8",
                    "atomic_and8": "effect_atomic_and8",
                    "io_port_read8": "effect_io_port_read8",
                    "io_port_write8": "effect_io_port_write8",
                    "tzcnt64": "kop_tzcnt64",
                    "mul32_wide": "ir_mul32_wide",
                    "load32": "kop_load32",
                    # This exact GS load has the stock typed current-task helper.
                    "current_task": "current_task",
                    "compare_mask32": "kop_compare_mask32",
                    "compare_mask64": "kop_compare_mask64",
                    "unsigned_pointer_clamp": "ir_unsigned_pointer_clamp",
                    "bit_scan32_first": "kop_bit_scan32_first",
                    "bit_scan32_last": "kop_bit_scan32_last",
                    "bit_scan64_last": "kop_bit_scan64_last",
                    "prefetch_hint": "ir_prefetch_hint",
                    "clear_page4k": "ir_clear_page4k",
                    "bit_scan64_last_simple": "ir_bsr64_simple",
                    "bit_scan32_first_simple": "kop_bit_scan32_first_simple",
                }
                row["lowering"] = ready_rules[semantic] if status == "ready" else "unmapped"
            writer.writerow(row)
    if args.header:
        args.header.parent.mkdir(parents=True, exist_ok=True)
        emit_header(args.header)
    if args.atomic64_header:
        args.atomic64_header.parent.mkdir(parents=True, exist_ok=True)
        emit_atomic_header(args.atomic64_header, 64)
    if args.atomic32_header:
        args.atomic32_header.parent.mkdir(parents=True, exist_ok=True)
        emit_atomic_header(args.atomic32_header, 32)
    if args.bit64_header:
        args.bit64_header.parent.mkdir(parents=True, exist_ok=True)
        emit_bit64_header(args.bit64_header)
    if args.compiler_barrier_header:
        args.compiler_barrier_header.parent.mkdir(parents=True, exist_ok=True)
        emit_compiler_barrier_header(args.compiler_barrier_header)
    if args.tzcnt64_header:
        args.tzcnt64_header.parent.mkdir(parents=True, exist_ok=True)
        emit_tzcnt64_header(args.tzcnt64_header)
    if args.load32_header:
        args.load32_header.parent.mkdir(parents=True, exist_ok=True)
        emit_load32_header(args.load32_header)
    if args.current_task_header:
        args.current_task_header.parent.mkdir(parents=True, exist_ok=True)
        emit_current_task_header(args.current_task_header)
    if args.cmp_mask_header:
        args.cmp_mask_header.parent.mkdir(parents=True, exist_ok=True)
        emit_cmp_mask_header(args.cmp_mask_header)
    print(f"forms={len(rows)} candidates={sum(totals.values())} "
          f"ready={sum(count for (_, status), count in totals.items() if status == 'ready')}")


if __name__ == "__main__":
    main()
