# Revisit denied imports with admitted providers (2026-10-04)

`provider_frontier.py` joins the selected cut, its matching-image guest
admissions, and the first-barrier decision table. It retries a rejected root
when the denied native symbol exactly names one admitted compiled export;
it does not guess at LTO-renamed static names. On the 175-admitted cut it
found `fc_mount` importing `vfs_get_tree` and `vfs_create_mount` importing
`alloc_vfsmnt`. Both providers already had admitted bodies, but these
callers still used earlier native-import objects.

The updated `vfs_create_mount` compiled with `alloc_vfsmnt` copied into the
unit and passed a focused stock-verifier load in a four-vCPU KVM guest.
`fc_mount` failed compilation when its admitted providers were copied in:
the pinned P pass needs an `atomic_add32` descriptor in that larger body.
It remains on its earlier object. Replacing only the admitted caller and
reloading the full selected set gave:

| Pinned 1,031-function cohort, same generated-registration image | BPF objects | Stock-verifier admitted | Native permission | Exclusive map | KOperation registration |
| --- | ---: | ---: | ---: | ---: | ---: |
| Before this provider binding | 868 | 175 | 277 | 20 | 0 |
| After this provider binding | **868** | **176** | **276** | **20** | **0** |

All nine KVM batches completed, with `vfs_create_mount` gained and no lost
admission. The full log has 274 readable native-permission terminals; RCU
console output interrupted two more cases. A separate two-object KVM load
recorded their exact denied symbols (`preempt_schedule_irq` and
`__alloc_frozen_pages_noprof`), giving 276 supported native-permission rows.
The same console burst split the successful `rcu_segcblist_accelerate`
`LOAD_RESULT` and case-return lines. `load_cut_set.py` now accepts its first
complete `PROGRAM ... PASS` line, which the loader prints only after a
successful `bpf_object__load()`, and can reparse completed batches. Reparse
checks the exact cases and guest image. The earlier and new batches reparse
to 175 and 176 admissions respectively.

Against V's older 867/173 decision table, the cumulative difference is
+1 compiled / +3 admitted; this step alone is 0/+1. The provider-bound
`vfs_create_mount` unit has 13 static native-call sites versus two in its
earlier object. Those are sites, not workload `D_L`. No composed BusyBox
workload was rerun; the latest separate route remains 23 substituted / 20
exercised. Synthetic-entry admission is not live execution, and arena
compatibility is isolation rather than verification.

Raw compiler, focused and nine-batch guest output, decisions, and reparse
evidence: `results/u-provider-tail-20261004/`. Paired prior counts and
KOperation diagnostic evidence: `results/u-cut-barriers-20261004/`.
Guest image SHA-256:
`290bfa776d8feb92106ecd7426152d8d6f0d9b8bd373e8afb63cc213b984bab6`.
