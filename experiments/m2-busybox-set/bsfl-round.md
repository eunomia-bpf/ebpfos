# Untied 32-bit BSF lowering, 2026-10-02

The generic x86 form classifier now recognizes pure `bsfl $1,$0` with the
untied `=r,r` constraint and `i32 (i32)` signature. The existing trailing-zero
KOperation receives a zero-extended input; its low 32-bit result is the BSF
index for nonzero inputs. BSF leaves its destination undefined for zero, so
the KOperation's defined zero result is valid for this form. Other constraints
and signatures remain unmapped.

The latest complete matching-image BusyBox set is **101/1,021 BPF compiled and
12/1,021 stock-verifier admissions** (`current.md`, raw
`results/m2-busybox-cycle-20261002/round-matching-20261002/`). This one-form
change clears the x86 preflight for exactly three additional executed-function
closures. An isolated rerun against the same Clang 18 LTO IR and guest image
moved those three from **0/3 to 3/3 BPF**, and from **0/3 to 1/3 stock-verifier
admissions**. `__hrtimer_get_next_event` passed; `__remove_hrtimer` and
`hrtimer_update_next_event` reached ordinary `verifier_invalid_access`
failures. The full 1,021-function total has not been rerun with this change,
so no new full-set total is claimed.

Raw classifier rows, compiler outputs, and a completed four-vCPU KVM verifier
batch are under `results/m2-busybox-bsfl-20261002/`. The guest image SHA-256 is
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
The verifier result is synthetic-entry load admission, not live execution;
arena compat provides isolation, not verification.
