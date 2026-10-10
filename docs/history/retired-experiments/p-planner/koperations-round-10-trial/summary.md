# KOperation whole-tree round 10 trial

The exact `lock addl $0,-4(%rsp)` full-barrier form occurs at 45 sites in
27 of the fixed candidates. The trial lowered it to the existing atomic32
KOperation's fetch-add-zero on initialized private stack memory, retaining
the LLVM memory clobber. The generated BPF ELF placed a zero-initialized
stack word, pointer, sidecar and atomic32 call before the return. This
would reuse the verifier-checked atomic proof and bound native `lock xadd`
emit; no kernel change was needed.

A direct 4-vCPU KVM probe using the existing atomic32 descriptor on a BPF
stack word passed: the stock verifier accepted it, the JIT contained the
native `lock xaddl` bytes once, and the call returned the initialized zero.
All earlier atomic/bit/compiler-barrier probes passed in the same run.
Raw: `results/p-kop-20261001/round-15-stack-barrier/`. The guest image hash
is recorded there; its image was built from kernel `c96ad6a5a` while the
shared submodule checkout had moved ahead.

The 139-candidate trial at
`results/p-kop-20261001/{whole-tree-full-barrier-trial,whole-tree-full-barrier-trial-kvm}/`
remained **27/139 BPF codegen, 0/139 verifier acceptance, 0/139 takeover**.
All 27 ELFs were tried in the 4-vCPU guest. Loader stops remain 24 missing
external BTF, one missing program type, one unsupported extern section, and
one no-program object. Two codegen stops moved from unmapped asm to a later
backend error, but no candidate newly reached codegen. The trial lowering
was therefore removed from the active generator and IR pass. The stack
probe stays as evidence that this existing KOperation supports a verifier-
checked private-stack atomic operation; it does not establish a whole-tree
barrier admission or takeover. Arena compat isolation is not verification.
