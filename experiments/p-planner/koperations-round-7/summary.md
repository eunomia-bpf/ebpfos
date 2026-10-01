# KOperation whole-tree round 7

The transitive-provider table adds a non-atomic 64-bit bit-reset form used
at 33 sites in seven same-build provider units. Its generated KOperation
proof performs a plain eBPF load, bit clear and store; the bound x86 emit
uses `btrq` without a lock prefix. This keeps the source operation's
non-atomic memory behavior. The merged catalog has 27 ready forms among
72 classified machine-operation forms.

Kernel `490f4896e` passed a real 4-vCPU KVM run at
`results/p-kop-20261001/round-13-bit-reset-nolock-committed/`. The verifier
accepted the new proof for bit 67, the JIT contained the expected unlocked
`btrq` bytes once, and a two-word map changed from `{8,8}` to `{8,0}`.
The other four bit cases, 14 atomic-family cases, 4,000-call xadd comparison,
and compiler-barrier case also passed. The image included concurrent
uncommitted kernel work outside this descriptor; the raw image hash is saved.

Clang/LLVM smoke at `results/p-kop-20261001/compiler-smoke-round7/`
emitted BPF ELF for all 27 ready forms. On an actual transitive provider,
`lib/idr.ll`, the LLVM pass replaced its `btrq` call with a bit64
KOperation sidecar/call; `opt` reported 13 changes and nine other unlowered
forms (`results/p-kop-20261001/transitive-frontier/idr-lower.log`). This
provider result is IR lowering evidence, not BPF codegen or verifier
admission.

The 139-candidate whole-tree run is under
`results/p-kop-20261001/{whole-tree-round-7,whole-tree-round-7-kvm}/`.
**26/139 reach BPF codegen, 0/139 verifier acceptance, 0/139 takeover**;
the count is unchanged because the new form is outside these original
source units. All 26 ELFs were tried in KVM: 23 stop at missing external
BTF, one at missing program type, one at unsupported extern section, and
one has no recognized program. Codegen stops are 53 register constraints,
28 unmapped asm, 26 call ABI, three memcpy builtin, two signed division,
and one return ABI. Arena compat isolation is not verification.
