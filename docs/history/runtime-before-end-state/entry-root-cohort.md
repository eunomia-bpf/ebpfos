# Checked output roots on the matching BusyBox image

The saved BusyBox execution set contains 1,021 exact-joined functions.
Its committed baseline at the matching image is 101 BPF compilations and
12 stock-verifier admissions. Of these, 51 compiled functions first failed
with scalar invalid-access under F's synthetic null-pointer entry.

The generic `first-output` pass uses a checked 16-byte map value only when
one null pointer argument has fixed-offset stores within that extent and no
reads or escapes. The source closure and stock verifier are unchanged.
All 51 control/candidate pairs were submitted in real four-vCPU KVM guests
on image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`
(kernel source `860ca4a0`, Clang/LLVM 18.1.3). The F/P/U/arena compiler
artifacts are from baseline revision `8245772a`; the additional root pass
is `f2221699`.

| Cohort outcome | Control | Checked output root |
| --- | ---: | ---: |
| Guest cases completed | 51 | 51 |
| Stock-verifier admission | 0 | 2 |
| Scalar invalid-access rejection | 51 | 49 |

`set_normalized_timespec64` and `calc_wheel_index` admitted. The third
case with a root lookup, `find_submount`, still failed on a separate scalar
pointer. One serial log (`find_task_by_pid_ns`) interleaved printk with a
case marker; its raw verifier log still reports scalar invalid access.
Every guest reached `F_GUEST_END`. The minimal image lacks shutdown
`ioperm`, so QEMU exited 0 after the completed case loop.

Raw paired logs, ELFs, hashes, and the 51-row summary:
`results/r-busybox-entry-root-cohort-20261002/`. Generated guest root files
and initramfs archives were removed after the guest logs were retained.
This is an opt-in diagnostic comparison. The full 1,021-function metric
has not been rerun and remains 101/12; no live component execution or
takeover is claimed. A map root supplies bounded compat state but not
Linux object identity or abstract-state equivalence. Arena compat safety
is isolation, not verification.
