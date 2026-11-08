# Exact-image import registration audit (2026-10-05)

The registration generator's host build had stopped compiling after the
per-program field API added `struct bpf_ebpfos_field_access` to libbpf's
header: the build used the host's older `<linux/bpf.h>`. The build script now
puts the pinned kernel's tool UAPI headers first. Building and running the
generator against the pinned `f696333e3` vmlinux and current cut binding
manifest succeeds: 1,363 distinct native candidates, 18 selected for the
existing syscall-hook set, and 45 eligible candidates deferred by its
remaining capacity.

Crossing that report with all nine matching-image cut guest logs gives the
165 first native-permission failures: 76 unsupported returns (mostly void
effects), 56 mutable-pointer effects, 27 pointer returns without lifetime
metadata, four foreign pointer types, and two symbols absent from the input
manifest. **None** is classified eligible or deferred by capacity. The
largest single denied calls are `_raw_spin_lock_irqsave` (14),
`try_to_wake_up` (6), and `down_write` / `_raw_spin_lock_irq` (5 each).
Registering those native calls with flags inferred only from their BTF
prototypes would omit lock state, pointer ownership or other effects; this
audit therefore makes no registration or verifier-policy change.

Raw generator binary, report and generated candidate list:
`results/u-audit-20261005/`. Inputs: pinned vmlinux SHA-256
`98ebcb70e38b4059154d8a7c5f544d402a98c228e92ea5d213e46806c4afbbe8`,
`results/m2-probe-debug-20261005/cut/stream/bindings.tsv` SHA-256
`fc5b15fe75463059c92edc9376f5e78d9ca83ec582e0e8663329c1d45aee2da4`,
and matching-image guest logs under `results/u-program-fields-20261005/cut/`.
The last exact-image full cut remains **891 compiled / 224 admitted** on
the pinned 1,031 functions, with **165** native-permission, **0** exclusive-map
and **0** unregistered-KOperation first failures. This build repair moves
**0 compiled / 0 admitted / 0 composed**; the guest objects and image did
not change. Synthetic-entry admission is not live execution; arena
compatibility gives isolation, not verification.
