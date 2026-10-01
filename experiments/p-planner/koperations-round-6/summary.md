# KOperation whole-tree round 6

The semantic table now recognizes three `lock subl/subq` forms. The LLVM pass
negates the operand and uses the existing verifier-proved atomic-add
KOperation; for forms that return the x86 zero flag, it compares the old
value plus the negated operand with zero. This is a generic modular-integer
identity, with no new kernel descriptor or verifier rule. The candidate
catalog has 25 ready forms out of 41 measured machine-operation forms.

The Clang/LLVM smoke at `results/p-kop-20261001/compiler-smoke-round6-trial/`
emitted BPF ELF for all 25 ready forms. In a real 4-vCPU KVM guest at
`results/p-kop-20261001/round-12-subtract/`, 32-bit and 64-bit atomic-add
KOperations with a negative delta both passed verifier admission, emitted
the expected native bytes, and changed 35 to 30 while returning 35. The
prior atomic, bit and compiler-barrier probes also passed.

Whole-tree raw output is
`results/p-kop-20261001/{whole-tree-round-6-trial,whole-tree-round-6-trial-kvm}/`.
**26/139 reach BPF codegen, 0/139 verifier acceptance, 0/139 takeover**;
the count and first-stop clusters are unchanged from round 5. None of the
26 generated ELFs contains a new subtract lowering. All 26 were tried in
KVM; 23 stop at missing external BTF, one at missing program type, one at an
unsupported extern section, and one has no recognized program. The 113
codegen stops are 53 x86 register constraints, 28 unmapped asm, 26 BPF call
ABI, three memcpy builtin, two signed division and one return ABI.

Per-CPU/current access remains a semantic stop. The current generic
KOperation proof validator rejects calls and pseudo pointer loads, while
the available `get_current_task_btf` and `this_cpu_ptr` paths need those
mechanisms to establish verifier-typed pointer identity. The full hardware
fence still needs a memory-order proof. Arena compat isolation does not
establish verification.
