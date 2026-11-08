# BusyBox notrace preemption thunk, 2026-10-03

The generic U machine pass now recognizes `call preempt_schedule_notrace_thunk`
with the same exact register constraints as `preempt_schedule_thunk`. It lowers
the matched `__preempt_count` decrement and guarded schedule call together to
the existing `bpf_preempt_enable` kfunc. A mismatched form remains inline asm;
the stock verifier remains unchanged. The preflight table marks only that
exact call shape as a candidate.

The focused `rcu_is_watching` closure advanced from preflight failure to a
BPF object admitted by the stock verifier in a real four-vCPU KVM guest
(`results/u-busybox-notrace-20261003/target/`). This function is **not** one
of the 993 selected BusyBox-executed roots, so this admission is not a set
count increase.

For the complete 993-function set, the candidate uses the prior U machine
pass (`dd6f576f`) plus only this notrace rule, the same pinned F/P, ABI,
root, IRQ pair and arena passes, Clang/LLVM 18.1.3, linked IR, and
matching bzImage SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
KOperation BTF IDs were extracted from that bzImage (table SHA-256
`97295b1414f08e893136bc1f9651f0151b88cd64978dfb67347335de9b67bd6e`).
The generated machine table differs from the prior table at exactly one row:
form 689 changes from `unmapped` to `u_preempt_schedule_thunk`. Both KVM
guest batches ended with `F_GUEST_END` and exit code 0. The prior run's
generated import-binding table was removed by concurrent cleanup; this run
used the surviving `fget`/`fput` binding table, so the comparison is not fully
paired for import bindings.

| Matching-image set | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Previous controlled run | 160/993 | 60/993 |
| Notrace rule | 160/993 | 60/993 |
| Change | **0** | **0** |

The admitted and compiled root sets are identical. The new rule removes
preflight stops for 15 functions outside the selected set and changes the
first blocker for many selected closures, but those closures still hit other
unmapped forms. The pipe-write slice remains 4/16 compiled and 1/16 admitted.
Raw complete coverage, guest logs, inputs, and the pinned machine-pass source:
`results/u-busybox-notrace-20261003/full/`. Intermediate bitcode, assembly,
and guest initramfs copies were deleted after the run. A separate exploratory
run using the later per-CPU counter pass and stale BTF IDs was discarded;
its guest rejected KOperation IDs from a different image before instruction
analysis. The counts above use image-derived IDs.

These are synthetic-entry load admissions, not live BusyBox replacement.
Arena compatibility provides isolation, not verifier admission.
