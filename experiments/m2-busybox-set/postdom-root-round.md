# Required-dereference entry roots on the matching BusyBox set

The M2 runner now uses the latest committed generic entry-root compiler pass
for new runs, independently of a pinned F/P/U/ABI pass revision. Resume keeps
the exact entry-root revision recorded in the run. The newly selected pass
(`9672af65`) binds one diagnostic map-backed argument when a direct entry
access, or one direct callee, necessarily dereferences it on every returning
path. The stock verifier still checks all emitted memory accesses.

The paired complete **1,021-function** comparison used Clang/LLVM 18.1.3,
the matching Linux 7.1.8 image (SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`),
and real four-vCPU KVM guests. Saved F, P, U, ABI, machine, splitter,
machine-table and KOperation-generator source snapshots are byte-identical
across arms. Both arms use the same 4,096-byte diagnostic roots and disable
dead-data pruning. Only the entry-root source revision changes, from
`2bcaf8a6` to `9672af65`. Both candidate guests reached `F_GUEST_END` and
QEMU exited zero.

| Matching-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Bounded-entry control | 163 | 38 |
| Required-dereference root | 163 | 40 |
| **Change** | **0** | **+2** |

All 1,021 compilation outcomes match. `__zone_watermark_ok` and
`kernfs_active` alone change from `verifier_invalid_access` to admission;
all 38 prior admissions remain. A focused real-KVM run of the 55 prior
invalid-access rows also admitted exactly these two.

Raw control: `results/m2-busybox-root-20261003/full/`. Raw candidate and
focused run: `results/m2-busybox-postdom-20261003/{full,invalid55}/`.
The map values are diagnostic compat state, not native Linux objects.
These admissions are not composed BusyBox execution or live replacement;
arena isolation is not verification.
