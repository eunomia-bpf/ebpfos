# KOperation proof image BTF line offsets

The clean pinned BusyBox census had ten line-metadata stops: four explicit
`Invalid line_info` and six `Invalid insn code at line_info`. The latter were
initially classified as generic verifier rejections. All four explicit cases
contain compiler-barrier KOperation calls. The pinned kernel copied
and validated BTF line records after expanding KOperation proofs; sidecar
removal had already shortened the temporary program, so late records still
described the original instruction layout and exceeded its new length.

The L1 change invokes the existing stock BTF line validator immediately
after original subprogram discovery for programs with KOperations. The
existing verifier instruction patch/remove helpers then carry those validated
line offsets through proof expansion. The later BTF check uses these already
validated records. Other programs follow the unchanged validator path. No
instruction bytes, verifier limits or admission rule changed.
The kernel fix is `08c459978` on `ebpfos/v7.1.8`.

An isolated Clang LTO image built from the pinned `860ca4a0` source with both
L1 BTF fixes has SHA-256
`8ce2a9b7cb0b70132f1160e14606b1821b796dbfd278b50e8c448e0be3a7640a`.
Its KOperation BTF IDs were extracted from that image, and the 14 selected
source-derived objects were regenerated with those IDs. In a real four-vCPU
KVM guest, all four former line-info failures reached later verifier checks:
`rcu_watching_snap_save`, `hrtimer_active` and `make_visible` reached invalid
access; `ktime_expiry_to_cycles` reached a pointer-type failure. All ten
previously admitted controls still passed. **No new admission is claimed.**

A separate guest diagnostic changed the first submitted line offset from 0
to 1 for `hrtimer_active`. The existing validator rejected it with `missing
bpf_line_info for func#0` before instruction verification. This request
mutation was diagnostic only and is not part of the compiler or runtime.

All 14 load cases reached `F_GUEST_END`. The minimal guest lacks `ioperm`, so
`/f-exit` failed after the case loop and QEMU exited 0. This is a
patch-isolation diagnostic, not a matching-image global baseline or component
execution. Raw compiler objects, KVM log and per-function rows:
`results/m2-kop-line-trial-20261002/`. Raw isolated build and KOperation IDs:
`results/m2-kop-funcinfo-20261002/`. Arena compat isolation is not
verification. A later clean build from the committed `08c459978` gitlink
cleared all ten line-metadata stops in its traced-function census. That
same-image run is reported in `clean-line-pinned.md`.
