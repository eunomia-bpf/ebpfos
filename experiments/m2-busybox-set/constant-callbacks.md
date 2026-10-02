# Constant callback closure, 2026-10-02

The extractor's optional `--constant-callbacks` mode copies a linked-IR
function passed as a constant call argument into the selected unit. It also
records that edge in the direct-call manifest, so x86 preflight can inspect
the copied body. It does not traverse global initializer tables.

On the matching BusyBox image (SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`),
`__dequeue_entity` passed `min_vruntime_cb_rotate` to its copied
`__rb_erase_color` helper. The previous unit omitted the callback body and
LLVM 18 emitted five unsupported indirect `callx` instructions. With the
callback copied, `opt -passes=internalize,ipsccp<func-spec>,verify` made all
five calls direct. LLVM assembly plus `llvm-mc` emitted a BPF ELF with no
undefined symbols and no `callx`. The stock verifier in a real four-vCPU KVM
guest rejected that ELF on a separate `R1 invalid mem access 'scalar'` from
the synthetic null entry arguments. This selected root moved **0/1 to 1/1
BPF compiled**, and **0/1 to 0/1 verifier admitted**. Raw object and guest
log: `results/m2-busybox-constant-callbacks-20261002/`; temporary compiler IR
was removed after inspection.

Latest complete matching-image set remains **104/1,021 BPF compiled and
13/1,021 admitted** (`results/m2-busybox-bsfl-full-20261002/`). The optional
closure mode has not been run over that complete set. Synthetic-entry load
admission is not execution; arena isolation is not verification.
