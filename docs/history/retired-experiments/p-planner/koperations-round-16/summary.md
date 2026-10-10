# KOperation whole-tree round 16

The exact x86 `pause` form now has a KOperation variant. Its one-instruction
eBPF proof returns zero without changing memory; the IR retains the source
compiler memory clobber. The bound x86 emission executes `pause` and clears
the unused return register. This models `pause` as a spin-wait hint with no
architectural state change. Kernel `717de9f3c` was pushed first.

Real 4-vCPU KVM at `results/p-kop-20261001/round16-pause/` accepted both
the compiler-barrier and pause proofs, found each expected native sequence
once, and returned zero. All existing KOperation probes passed. The pinned
image SHA-256 is
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`.
The guest reported Linux `7.1.8-00193-g72237ebe70b9-dirty`, Clang/LLVM
18.1.3, and barrier BTF ID 61322; the image was built from a shared dirty
checkout before the KOperation commit. All **37 ready forms** emitted BPF
ELF in `compiler-smoke-round16-current-id/`.

The fixed 139-candidate loop remains **35/139 BPF codegen, 0/139 verifier
passes, 0/139 takeovers**. All 35 emitted ELFs were attempted in the same
4-vCPU guest at `whole-tree-round-16-kvm/`; 31 first miss external BTF, two
have unsupported extern sections, one lacks a program type, and one has no
recognized program. An extra shared-build `null_blk` module lacks the saved
x86 IR input and is excluded from the committed fixed-candidate table.

On M2's saved 50,585-function LTO inventory, exact preflight relative to
round 15 releases **30 direct-call closures** (39,423 to 39,393 blocked),
with no new preflight blocks. All 30 released closures emitted BPF ELF with
the dedicated pause descriptor in `global-round16-all/`. This is a measured
codegen gain on the released set, not a full new 50,585-function census.
The earlier diagnostic compiler-barrier mapping also emitted 30/30 ELFs;
it remained under `global-pause-trial/` and is not in the active table.

All 30 new ELFs were attempted in a 4-vCPU KVM guest at
`global-round16-all-kvm/`: three synthetic entries passed the stock
verifier; six stopped before it on missing external BTF; the rest have
verifier or metadata failures in the raw log. These objects use M2's older
LTO image and the new KOperation guest image, so the result is **cross-image
diagnostic evidence**. The synthetic entry may skip the pause path. It is
neither matching-image verifier coverage nor source behavior, differential
test, or takeover evidence. Arena compat isolation is not verification.
