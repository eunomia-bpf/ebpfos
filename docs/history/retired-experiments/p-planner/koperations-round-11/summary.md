# KOperation whole-tree round 11

The strict table adds one ready 64-bit `tzcnt` form, used at ten sites in
nine original candidates and 209 sites in 17 transitive provider units.
The generated descriptor's 34 ordinary eBPF instructions count trailing
zeros by fixed-width branches and return 64 for zero. The bound x86 emit is
`tzcnt %rdi,%rax`; the kernel checks BMI1 support because older CPUs read
this encoding as `bsf`, whose zero-input result differs. The table now has
31 ready forms among 73 classified machine-operation forms.

Kernel `f67f27efe` passed a real 4-vCPU KVM run at
`results/p-kop-20261001/round-17-tzcnt-proof-branch/`. The stock verifier
accepted all seven tested inputs, including zero and bit 63; each JIT image
contained the expected native bytes once and returned the expected count.
All prior atomic, bit and compiler-barrier probes also passed. The first
guest run, `round-16-tzcnt-committed/`, rejected a proof branch that left
the KOperation region; the corrected proof branches to its final in-region
instruction. The raw logs preserve both outcomes. The shared guest image
included concurrent uncommitted kernel changes; its hash is recorded.

Clang/LLVM 18.1.3 smoke emitted BPF ELF for all 31 ready forms at
`results/p-kop-20261001/compiler-smoke-round11/`. The actual `mgts_fops`
closure contains three generated `tzcnt` sidecar/call pairs. On the fixed
139-candidate set, **28/139 reach BPF codegen, 0/139 verifier acceptance,
0/139 takeover**. All 28 ELFs were tried in the real 4-vCPU guest under
`results/p-kop-20261001/whole-tree-round-11-kvm/`: 25 miss external BTF,
one misses a program type, one has an unsupported extern section and one
has no recognized program. The newly compiled `mgts_fops` ELF misses BTF
for `__tracepoint_inode_set_ctime_to_ts`. Codegen stops are 53 register
constraints, 28 unmapped asm, 26 call ABI, three memcpy builtin and one
return ABI. Arena compat isolation is not verification.

The read-only strict preflight on M2's saved 50,585-function LTO inventory
removes 424 directly blocked functions and 211 affected direct-call closures
relative to round 8 (`global-preflight-units.tsv`). The saved LTO image
predates this descriptor, so those changes are classification only, not
codegen or verifier results. Raw comparison:
`results/p-kop-20261001/global-tzcnt-preflight-fixed/`.
