#!/usr/bin/env python3
"""Generate KOperation data from a concrete x86 MC instruction and its proof.

Only recipes with an explicit verifier proof and native ABI are emitted. An
opcode without such a recipe remains an inventory row, never a ready lowering.
"""

import argparse
import csv
import hashlib
import json
import pathlib
import re
import subprocess


MC_INST = re.compile(r"# <MCInst #\d+ ([A-Za-z_][A-Za-z_0-9]*)(?:>|\s)")
ENCODING = re.compile(r"# encoding: \[([^]]*)\]")
BYTE = re.compile(r"0x([0-9a-fA-F]{2})")
PROOFS = {
    "return_zero": ("BPF_MOV64_IMM(BPF_REG_0, 0)",),
    "typed_effect": ("BPF_RAW_INSN(BPF_JMP | BPF_CALL, 0, "
                     "BPF_PSEUDO_KFUNC_CALL, 0, 0)",),
}
PROOF_OPCODES = {"return_zero": {"PAUSE"},
                 "typed_effect": {"PUSHF64", "CLI", "POPF64", "STI", "RDTSC", "RDTSCP", "RDSEED64", "CPUID",
                                  "MOV64rc", "READ_CR0", "READ_CR2", "READ_CR4", "RELOAD_CR3",
                                  "CLFLUSH", "CLFLUSHOPT", "CLWB", "INVLPG",
                                  "PREFETCHT0", "PREFETCHW"}}
PROOF_KINDS = {"return_zero": 1, "typed_effect": 2}
TYPED_EFFECTS = {
    "PUSHF64": ("u64=RFLAGS;stack-push-by-lifter",
                (("popq %rax", "POP64r"),)),
    "CLI": ("void=save-RFLAGS-and-disable-IF;token=*flags",
            (("pushfq", "PUSHF64"),
             ("popq %rax", "POP64r"),
             ("movq %rax, (%rdi)", "MOV64mr"),
             ("{opcode}", "CLI"))),
    "POPF64": ("void=restore-RFLAGS-from-verified-irq-token",
               (("movq (%rdi), %rax", "MOV64rm"),
                ("pushq %rax", "PUSH64r"),
                ("{opcode}", "POPF64"))),
    "STI": ("void=enable-IF-from-verified-irq-token;requires-initial-IF=1",
            (("{opcode}", "STI"),
             ("movl $0, %eax", "MOV32ri"))),
    "MOV64rc": ("u64=CR3;source=cr3;destination=rax", ()),
    "READ_CR0": ("u64=CR0;source=cr0;destination=rax", ()),
    "READ_CR2": ("u64=CR2;source=cr2;destination=rax", ()),
    "READ_CR4": ("u64=CR4;source=cr4;destination=rax", ()),
    "RELOAD_CR3": ("write-current-CR3;return=0",
                   (("mov %cr3, %rax", "MOV64rc"),
                    ("{opcode}", "MOV64cr"),
                    ("xor %eax, %eax", "XOR32rr"))),
    "RDTSC": ("u64=rdtsc()",
              (("shlq $32, %rdx", "SHL64ri"),
               ("orq %rdx, %rax", "OR64rr"))),
    "RDTSCP": ("u64=rdtscp();*aux=TSC_AUX",
               (("movl %ecx, (%rdi)", "MOV32mr"),
                ("shlq $32, %rdx", "SHL64ri"),
                ("orq %rdx, %rax", "OR64rr"))),
    "RDSEED64": ("u64=rdseed();*success=CF",
                 (("setc (%rdi)", "SETCCm"),)),
    "CPUID": ("u64=(EBX:EAX);*out=(EDX:ECX);in=(leaf,subleaf)",
              (("pushq %rbx", "PUSH64r"),
               ("movl %edi, %eax", "MOV32rr"),
               ("movl %esi, %ecx", "MOV32rr"),
               ("movq %rdx, %r8", "MOV64rr"),
               ("{opcode}", "CPUID"),
               ("shlq $32, %rbx", "SHL64ri"),
               ("orq %rbx, %rax", "OR64rr"),
               ("shlq $32, %rdx", "SHL64ri"),
               ("orq %rdx, %rcx", "OR64rr"),
               ("movq %rcx, (%r8)", "MOV64mr"),
               ("popq %rbx", "POP64r"))),
    "CLFLUSH": ("clflush(*ptr);return=0",
                (("xor %eax, %eax", "XOR32rr"),)),
    "CLFLUSHOPT": ("clflushopt(*ptr);return=0",
                   (("xor %eax, %eax", "XOR32rr"),)),
    "CLWB": ("clwb(*ptr);return=0",
             (("xor %eax, %eax", "XOR32rr"),)),
    "INVLPG": ("invlpg(addr);return=0",
               (("xor %eax, %eax", "XOR32rr"),)),
    "PREFETCHT0": ("prefetcht0(*ptr);return=0",
                   (("xor %eax, %eax", "XOR32rr"),)),
    "PREFETCHW": ("prefetchw(*ptr);return=0",
                  (("xor %eax, %eax", "XOR32rr"),)),
}
KFUNC_ABI = {
    "PAUSE": ("bpf_ebpfos_kop_compiler_barrier", "void()"),
    "PUSHF64": ("bpf_ebpfos_kop_pushf64", "u64()"),
    "CLI": ("bpf_ebpfos_kop_cli_save", "void(unsigned long*)"),
    "POPF64": ("bpf_ebpfos_kop_popf64_restore", "void(unsigned long*)"),
    "STI": ("bpf_ebpfos_kop_sti_restore", "void(unsigned long*)"),
    "MOV64rc": ("bpf_ebpfos_kop_read_cr3", "u64()"),
    "READ_CR0": ("bpf_ebpfos_kop_read_cr0", "u64()"),
    "READ_CR2": ("bpf_ebpfos_kop_read_cr2", "u64()"),
    "READ_CR4": ("bpf_ebpfos_kop_read_cr4", "u64()"),
    "RELOAD_CR3": ("bpf_ebpfos_kop_reload_cr3", "u64()"),
    "RDTSC": ("bpf_ebpfos_kop_rdtsc", "u64()"),
    "RDTSCP": ("bpf_ebpfos_kop_rdtscp", "u64(u32*)"),
    "RDSEED64": ("bpf_ebpfos_kop_rdseed64", "u64(u8*)"),
    "CPUID": ("bpf_ebpfos_kop_cpuid", "u64(u32,u32,u64*)"),
    "CLFLUSH": ("bpf_ebpfos_kop_clflush", "u64(u8*)"),
    "CLFLUSHOPT": ("bpf_ebpfos_kop_clflushopt", "u64(u8*)"),
    "CLWB": ("bpf_ebpfos_kop_clwb", "u64(u8*)"),
    "INVLPG": ("bpf_ebpfos_kop_invlpg", "u64(u64)"),
    "PREFETCHT0": ("bpf_ebpfos_kop_prefetcht0", "u64(u8*)"),
    "PREFETCHW": ("bpf_ebpfos_kop_prefetchw", "u64(u8*)"),
}
# The generated descriptor list uses these reviewed host availability guards.
# They are not inferred from an instruction's bytes.
HOST_BINDINGS = {
    "PUSHF64": ("true", False),
    "CLI": ("true", True),
    "POPF64": ("true", True),
    "STI": ("true", True),
    "MOV64rc": ("true", True),
    "READ_CR0": ("true", True),
    "READ_CR2": ("true", True),
    "READ_CR4": ("true", True),
    "RELOAD_CR3": ("true", True),
    "RDTSC": ("true", False),
    "RDTSCP": ("EBPFOS_KOP_HOST_RDTSCP", False),
    "RDSEED64": ("EBPFOS_KOP_HOST_RDSEED", False),
    "CPUID": ("true", False),
    "CLFLUSH": ("EBPFOS_KOP_HOST_CLFLUSH", False),
    "CLFLUSHOPT": ("boot_cpu_has(X86_FEATURE_CLFLUSHOPT)", True),
    "CLWB": ("boot_cpu_has(X86_FEATURE_CLWB)", True),
    "INVLPG": ("true", True),
    "PREFETCHT0": ("true", True),
    "PREFETCHW": ("boot_cpu_has(X86_FEATURE_3DNOWPREFETCH)", True),
}
GPR64 = {"rax", "rbx", "rcx", "rdx", "rsi", "rdi", "rbp", "rsp",
         *(f"r{index}" for index in range(8, 16))}
SOURCE_REQUIREMENTS = {
    "PUSHF64": "modeled_stack_push",
    "CLI": "matched_irq_save_restore_region",
    "POPF64": "same_verified_irq_token",
    "STI": "same_verified_irq_token_and_initial_IF_enabled",
    "INVLPG": "address_scalar_preserved",
    "RELOAD_CR3": "adjacent_CR3_read_value_only",
}


def mc_instruction(assembly, llvm_mc="llvm-mc"):
    """Return LLVM's opcode identity and exact bytes for one bound instruction."""
    run = subprocess.run(
        [llvm_mc, "-triple=x86_64-pc-linux-gnu", "-show-inst", "-show-encoding"],
        input=assembly + "\n", text=True, capture_output=True, check=False)
    if run.returncode:
        raise ValueError(f"MC rejected {assembly!r}: {run.stderr.strip()}")
    opcodes = MC_INST.findall(run.stdout)
    encodings = ENCODING.findall(run.stdout)
    if len(opcodes) != 1 or len(encodings) != 1:
        raise ValueError(f"expected one concrete MC instruction: {assembly!r}")
    encoded = encodings[0]
    if not re.fullmatch(r"\s*0x[0-9a-fA-F]{2}(?:\s*,\s*0x[0-9a-fA-F]{2})*\s*", encoded):
        raise ValueError(f"encoding contains unresolved operands: {encoded!r}")
    return opcodes[0], bytes(int(x, 16) for x in BYTE.findall(encoded))


def decoded_mc_instruction(encoded, llvm_mc="llvm-mc"):
    """Identify one x86 MC instruction from bytes emitted by a source .byte form."""
    if not encoded:
        raise ValueError("source encoding is empty")
    run = subprocess.run(
        [llvm_mc, "-disassemble", "-triple=x86_64-pc-linux-gnu", "-show-inst"],
        input=" ".join(f"0x{byte:02x}" for byte in encoded) + "\n",
        text=True, capture_output=True, check=False)
    if run.returncode:
        raise ValueError(f"MC rejected source encoding {encoded.hex()}: {run.stderr.strip()}")
    opcodes = MC_INST.findall(run.stdout)
    if len(opcodes) != 1:
        raise ValueError(f"expected one decoded MC instruction: {encoded.hex()}")
    return opcodes[0]


def literal_byte_directive(source_form):
    """Decode a literal x86 .byte directive without trusting its display label."""
    match = re.fullmatch(r"\s*\.byte\s+(.+?)\s*", source_form)
    if not match:
        raise ValueError(f"source form is not a literal .byte directive: {source_form}")
    parts = match.group(1).split(",")
    values = []
    for part in parts:
        token = part.strip()
        if not re.fullmatch(r"(?:0[xX][0-9a-fA-F]+|[0-9]+)", token):
            raise ValueError(f"source .byte contains a nonliteral byte: {source_form}")
        value = int(token, 0 if token.lower().startswith("0x") else 10)
        if value > 255:
            raise ValueError(f"source .byte value exceeds one byte: {source_form}")
        values.append(value)
    return bytes(values)


def validated_recipes(path, llvm_mc="llvm-mc"):
    recipes = json.loads(path.read_text())
    if not isinstance(recipes, list):
        raise ValueError("recipes must be a list")
    seen_ids = set()
    seen_encodings = set()
    output = []
    for item in recipes:
        recipe_id = item.get("id", item["opcode"])
        if not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", recipe_id):
            raise ValueError(f"invalid recipe ID {recipe_id!r}")
        opcode, encoded = mc_instruction(item["abi_asm"], llvm_mc)
        if opcode != item["opcode"]:
            raise ValueError(f"{item['opcode']}: MC produced {opcode}")
        if encoded.hex() != item["encoding_hex"]:
            raise ValueError(f"{opcode}: bound encoding changed")
        if recipe_id in seen_ids:
            raise ValueError(f"duplicate recipe ID {recipe_id}")
        if (opcode, encoded) in seen_encodings:
            raise ValueError(f"duplicate bound encoding {opcode}:{encoded.hex()}")
        seen_ids.add(recipe_id)
        seen_encodings.add((opcode, encoded))
        if item["proof"] not in PROOFS:
            raise ValueError(f"{opcode}: no reviewed proof recipe")
        if recipe_id not in PROOF_OPCODES[item["proof"]]:
            raise ValueError(f"{opcode}: proof does not model this opcode")
        if item["proof"] == "return_zero":
            if item["semantic"] != "no-architectural-state-change;spin-wait-hint":
                raise ValueError(f"{opcode}: return_zero proof cannot model {item['semantic']}")
            suffixes = (("xor %eax, %eax", "XOR32rr"),)
        else:
            expected_semantic, suffixes = TYPED_EFFECTS[recipe_id]
            if item["semantic"] != expected_semantic:
                raise ValueError(f"{opcode}: typed effect does not model {item['semantic']}")
        has_bound_opcode = any(assembly == "{opcode}" for assembly, _ in suffixes)
        native = b"" if has_bound_opcode else encoded
        for assembly, expected_opcode in suffixes:
            if assembly == "{opcode}":
                suffix_opcode, suffix = opcode, encoded
            else:
                suffix_opcode, suffix = mc_instruction(assembly, llvm_mc)
            if suffix_opcode != expected_opcode:
                raise ValueError(f"unexpected native ABI instruction: {suffix_opcode}")
            native += suffix
        semantic = item["semantic_id"]
        if not semantic.endswith(item["semantic"]):
            raise ValueError(f"{opcode}: semantic identity disagrees with proof")
        if recipe_id not in KFUNC_ABI:
            raise ValueError(f"{opcode}: no bound KOperation call ABI")
        if item["proof"] == "typed_effect" and recipe_id not in HOST_BINDINGS:
            raise ValueError(f"{opcode}: no reviewed host descriptor binding")
        output.append({**item, "id": recipe_id, "opcode": opcode, "instruction": encoded,
                       "native": native, "proof_insns": PROOFS[item["proof"]],
                       "proof_kind": PROOF_KINDS[item["proof"]],
                       "semantic_sha256": hashlib.sha256(semantic.encode()).digest()})
    return output


def c_bytes(value):
    return ", ".join(f"0x{byte:02x}" for byte in value)


def emit_header(recipes, path):
    lines = ["/* SPDX-License-Identifier: GPL-2.0-only */",
             "/* Generated by tools/componentizer/plan/opcode_koperation.py. */",
             "/* Include after linux/bpf.h and crypto/sha2.h. */",
             "enum ebpfos_kop_opcode_index {",
             *[f"\tEBPFOS_KOP_OPCODE_{item['id']} = {index},"
               for index, item in enumerate(recipes)],
             "};",
             "enum ebpfos_kop_opcode_proof_kind {",
             "\tEBPFOS_KOP_PROOF_RETURN_ZERO = 1,",
             "\tEBPFOS_KOP_PROOF_TYPED_EFFECT = 2,",
             "};",
             "struct ebpfos_kop_opcode_spec {",
             "\tconst char *opcode;",
             "\tu8 native_len;",
             "\tu8 native[48];",
             "\tu8 semantic_sha256[SHA256_DIGEST_SIZE];",
             "\tu8 proof_kind;",
             "\tu8 proof_len;",
             "\tstruct bpf_insn proof[8];",
             "};",
             "static const struct ebpfos_kop_opcode_spec ebpfos_kop_opcode_specs[] = {"]
    for item in recipes:
        if len(item["native"]) > 48 or len(item["proof_insns"]) > 8:
            raise ValueError(f"{item['opcode']}: descriptor bounds exceeded")
        lines += ["\t{", f'\t\t.opcode = "{item["opcode"]}",',
                  f'\t\t.native_len = {len(item["native"])},',
                  f'\t\t.native = {{ {c_bytes(item["native"])} }},',
                  f'\t\t.semantic_sha256 = {{ {c_bytes(item["semantic_sha256"])} }},',
                  f'\t\t.proof_kind = EBPFOS_KOP_PROOF_'
                  f'{"RETURN_ZERO" if item["proof"] == "return_zero" else "TYPED_EFFECT"},',
                  f'\t\t.proof_len = {len(item["proof_insns"])},']
        if item["proof_insns"]:
            lines.append("\t\t.proof = { " +
                         ", ".join(item["proof_insns"]) + " },")
        lines.append("\t},")
    lines.append("};")
    lines += ["#ifdef CONFIG_X86",
              "#define EBPFOS_KOP_HOST_RDTSCP boot_cpu_has(X86_FEATURE_RDTSCP)",
              "#define EBPFOS_KOP_HOST_RDSEED boot_cpu_has(X86_FEATURE_RDSEED)",
              "#define EBPFOS_KOP_HOST_CLFLUSH boot_cpu_has(X86_FEATURE_CLFLUSH)",
              "#else",
              "#define EBPFOS_KOP_HOST_RDTSCP false",
              "#define EBPFOS_KOP_HOST_RDSEED false",
              "#define EBPFOS_KOP_HOST_CLFLUSH false",
              "#endif"]
    for x86_only in (False, True):
        name = ("EBPFOS_KOP_TYPED_X86_ROWS" if x86_only else
                "EBPFOS_KOP_TYPED_PORTABLE_ROWS")
        rows = []
        for item in recipes:
            recipe_id = item["id"]
            if recipe_id not in HOST_BINDINGS:
                continue
            available, restricted = HOST_BINDINGS[recipe_id]
            if restricted == x86_only:
                kfunc_name = KFUNC_ABI[recipe_id][0]
                prefix = "bpf_ebpfos_kop_"
                if not kfunc_name.startswith(prefix):
                    raise ValueError(f"{recipe_id}: unsupported descriptor symbol")
                rows.append(f"\tX({kfunc_name[len(prefix):]}, {recipe_id}, {available});")
        if rows:
            lines.append(f"#define {name}(X) \\")
            lines.extend(row + (" \\" if index != len(rows) - 1 else "")
                         for index, row in enumerate(rows))
    path.write_text("\n".join(lines) + "\n")


def emit_manifest(recipes, path):
    with path.open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("recipe_id", "mc_opcode", "abi_asm", "instruction_hex", "native_hex",
                         "proof", "semantic_sha256", "kfunc_name", "kfunc_abi",
                         "source_requirement", "host_guard"))
        for item in recipes:
            kfunc_name, kfunc_abi = KFUNC_ABI[item["id"]]
            host_guard = ("true" if item["id"] == "PAUSE" else
                          HOST_BINDINGS[item["id"]][0])
            writer.writerow((item["id"], item["opcode"], item["abi_asm"],
                             item["instruction"].hex(), item["native"].hex(),
                             item["proof"], item["semantic_sha256"].hex(),
                             kfunc_name, kfunc_abi,
                             SOURCE_REQUIREMENTS.get(item["id"], "bind_recipe_abi"),
                             host_guard))


def emit_candidates(path, recipes, output, llvm_mc):
    ready = {(item["opcode"], item["instruction"]): item for item in recipes}
    candidates = json.loads(path.read_text())
    with output.open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("family", "source_kind", "source_name", "bound_register",
                         "bound_assembly", "mc_opcode", "encoding_hex",
                         "descriptor_status", "source_requirement"))
        for item in candidates:
            intrinsic = "intrinsic" in item
            assembly = (intrinsic_assembly(item["intrinsic"], item["register"])
                        if intrinsic else item["bound_assembly"])
            opcode, encoded = mc_instruction(assembly, llvm_mc)
            source_name = item["intrinsic"] if intrinsic else item.get(
                "source_form", assembly)
            source_bytes = None
            if "source_form" in item:
                source_bytes = literal_byte_directive(source_name)
            if "source_encoding_hex" in item:
                source_hex = item["source_encoding_hex"]
                if (not re.fullmatch(r"(?:[0-9a-fA-F]{2})+", source_hex) or
                        bytes.fromhex(source_hex) != encoded):
                    raise ValueError(f"source bytes disagree with bound instruction: {source_name}")
                declared_bytes = bytes.fromhex(source_hex)
                if source_bytes is not None and source_bytes != declared_bytes:
                    raise ValueError(f"source .byte disagrees with declared encoding: {source_name}")
                source_bytes = declared_bytes
            if source_bytes is not None:
                if source_bytes != encoded:
                    raise ValueError(f"source .byte disagrees with bound instruction: {source_name}")
                decoded = decoded_mc_instruction(source_bytes, llvm_mc)
                if decoded != opcode:
                    raise ValueError(f"source MC opcode {decoded} disagrees with {opcode}")
            recipe = ready.get((opcode, encoded))
            status = ("semantic_proof_needed" if not recipe else
                      "source_proof_required" if recipe["id"] in SOURCE_REQUIREMENTS
                      else "ready")
            writer.writerow((item["family"], "intrinsic" if intrinsic else "asm",
                             source_name,
                             item["register"] if intrinsic else "", assembly, opcode,
                             encoded.hex(), status,
                             (SOURCE_REQUIREMENTS.get(recipe["id"], "bind_recipe_abi")
                              if recipe else ("stack_ownership_and_continuation_proof"
                                              if intrinsic else "semantic_proof_needed"))))


def intrinsic_assembly(name, register):
    """Bind LLVM's physical-register intrinsics to the KOperation register ABI."""
    if register not in GPR64:
        raise ValueError(f"unsupported register metadata: {register}")
    if name == "llvm.read_register.i64":
        return f"mov %{register}, %rax"
    if name == "llvm.write_register.i64":
        return f"mov %rdi, %{register}"
    raise ValueError(f"unsupported machine intrinsic: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recipes", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--llvm-mc", default="llvm-mc")
    parser.add_argument("--candidates", type=pathlib.Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    recipes = validated_recipes(args.recipes, args.llvm_mc)
    emit_header(recipes, args.out / "koperation_opcode.generated.h")
    emit_manifest(recipes, args.out / "opcode-manifest.tsv")
    if args.candidates:
        emit_candidates(args.candidates, recipes, args.out / "candidate-opcodes.tsv",
                        args.llvm_mc)
    print(f"ready_opcodes={len(recipes)} " +
          " ".join(item["id"] for item in recipes))


if __name__ == "__main__":
    main()
