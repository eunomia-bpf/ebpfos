# KOperation whole-tree round 8

The generated atomic32/atomic64 descriptors now cover generic lock AND/OR
on 32/64-bit words. The proof sequences use eBPF atomic AND/OR followed by
a zero return; the bound native x86 emits use `lock and`/`lock or` followed
by the same zero return. The original source-side asm and constraints remain
in the measured lowering table. The merged catalog has 30 ready forms among
72 classified machine-operation forms, up from 27 ready forms in round 7.
The three newly ready measured forms occur at 23 sites in U's transitive
provider inventory; generic 32-bit AND is implemented but has no measured
form in that inventory.

Kernel `c96ad6a5a` passed a real 4-vCPU KVM run at
`results/p-kop-20261001/round-14-mask-committed/`. The verifier accepted
all four new proof sequences; each JIT image contained the expected native
bytes once. For both widths, AND changed 255 to 15 and OR changed 16 to 21;
the return was zero. All 18 atomic-family cases, the existing bit and
compiler-barrier cases, and the 4,000-call xadd comparison passed. The image
included concurrent uncommitted kernel work outside this descriptor; its
hash and kernel commit are saved in the raw run.

Clang/LLVM smoke at `results/p-kop-20261001/compiler-smoke-round8/`
emitted BPF ELF for all 30 ready forms. The same pass replaced lock AND
in actual `kernel/fork.ll` transitive-provider IR with a KOperation
sidecar/call (`results/p-kop-20261001/transitive-frontier/fork-lowered-round8.ll`).
That result is IR lowering evidence, not provider BPF codegen or verifier
admission.

The 139-candidate whole-tree run is under
`results/p-kop-20261001/{whole-tree-round-8,whole-tree-round-8-kvm}/`.
**26/139 reach BPF codegen, 0/139 verifier acceptance, 0/139 takeover**;
the count is unchanged because the newly covered forms occur outside these
original source units. All 26 ELFs were tried in KVM: 23 stop at missing
external BTF, one at missing program type, one at unsupported extern
section, and one has no recognized program. Codegen stops are 53 register
constraints, 28 unmapped asm, 26 call ABI, three memcpy builtin, two signed
division, and one return ABI. The missing import bindings and typed entries
remain the next whole-tree boundary. Arena compat isolation is not
verification.
