# KOperation whole-tree round 1

Target: the fixed 139 candidates (135 `fs/` file classes and four modules), built from normal x86 Kbuild LLVM IR. Compiler: Clang/LLVM 18.1.3, BPF v3. Target BTF ID 61449 came from the same built `vmlinux` as the guest image. Raw: `results/p-kop-20261001/{whole-tree-round-1,whole-tree-round-1-kvm,round-5-generated}/`.

The measured asm table has 688 rows: 302 distinct callsite asm forms, two target intrinsics, and 384 module asm directives. The generator identifies 33 candidate forms across 1,578 callsites: one `lock xaddq` form (11 sites) has a generated proof/native descriptor; 18 atomic forms need descriptors, two barrier forms need a memory-order proof, and 12 per-CPU/current forms need typed-pointer semantics. `candidates.tsv` and `classes.tsv` give each form and class. `lowering-table.tsv` leaves all non-annotation inline asm unlowered except the ready xadd64 form.

**Round 1:** BPF codegen 13/139, guest loader attempted 13, verifier 0/139, takeover 0/139. The 126 codegen stops cluster as 64 x86 register constraints, 30 unmapped asm, 26 BPF call ABI, three memcpy builtin, two signed division, and one BPF return ABI. Guest stops: ten missing external BTF, one missing program type, one unsupported extern section, and one no program. The IR pass emitted xadd64 KOperation sidecar/call pairs in five entry closures; none reached BPF ELF because of other stops. Thus whole-tree KOperation verifier coverage remains zero. The independent xadd64 probe in `round-5-generated` did pass the verifier and execute in real 4-vCPU KVM after the generator header was consumed by the kernel.

The earlier 39/139 codegen figure used builtin/import asm substitutions. This strict round removes those substitutions, so the figures describe different front ends. No compatibility component is claimed verified by an arena or by the 13 emitted ELFs.

Catalog erratum: form 286 (`lock addl $0,-4(%rsp)`) is a full memory barrier. This round's `classes.tsv` grouped it with `atomic_add32`; round 3 fixes that classification without changing codegen.
