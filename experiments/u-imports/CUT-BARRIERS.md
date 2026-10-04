# Cut import and loader barriers (2026-10-04)

V's published 867-compiled / 173-admitted decision table has 276 first
`calling kernel function ... is not allowed` rows, 20 exclusive-map rows,
and three `not registered as a KOperation` rows. None of the 276 denied
native names is in the generated 18-entry registration set. The matching
image uses a sleepable syscall component entry, so this is not a program-type
filter miss. Of the 276 rows, 256 name a pointer-bearing BTF prototype in
the available prototype audit; ten have scalar or void prototypes but
stateful effects; nine were absent from that earlier audit, and one terminal
name was interrupted by console output. The standard syscall kfunc hook has
a 256-entry merged-set limit, with only 18 entries available on this pinned
image. BTF visibility alone does not grant pointer lifetime, write, lock or
reference authority. Registering the other names merely to clear the first
diagnostic would not establish a safe typed call.

The generated-registration image shifted every existing KOperation BTF ID
by one. For example, the original `atomic32` ID 29722 names `fput` on that
image; the matching `atomic32` ID is 29723. `run.py` now compares each
supplied KOperation ID with the image that it compiles against and rejects a
stale table before compilation. Recompiling the three affected roots with
IDs extracted from the actual four-vCPU guest image removed all three
KOperation registration diagnostics. Two then failed on scalar pointer
access and one on an invalid BPF register; **none was admitted**.

| Paired full loads on the same generated-registration image | Compiled / 1,031 | Admitted | Native permission | Exclusive map | KOperation registration |
| --- | ---: | ---: | ---: | ---: | ---: |
| Previous selected cut | 868 | 175 | 277 | 20 | 3 |
| Three image-matched KOperation objects | 868 | 175 | 277 | 20 | 0 |

All nine corrected full-set KVM batches exited zero, with no gained or lost
admissions. The paired native-permission count is 277 rather than V's 276
because one previously missing/interleaved terminal (`shrink_dentry_list`)
was readable as `_raw_spin_lock` in these later guest logs. The current
868/175 includes the prior provider-propagation gains; against V's older
867/173 table the compiled/admitted difference is +1/+2, unrelated to this
KOperation correction. No composed workload or runtime `D_L` was measured;
the latest separate composed route remains 23 substituted / 20 exercised.

A focused source fallback retained `_raw_spin_lock` and
`_raw_spin_lock_irqsave` bodies in 43 denied callers. It compiled 28 and
admitted zero; 17 compiled objects reached another denied native import.
The fallback was not selected. A focused loader trial disabling mmap on
component global-data maps left all 20 exclusive-map diagnostics unchanged,
including eight roots with no global-data section; that edit was reverted.
The map lease is a real isolation condition and was not relaxed. Arena
compatibility isolates components; it does not verify them.

Raw tables, compiler outputs and KVM logs are in
`results/u-cut-barriers-20261004/`, including `baseline-decision-table.tsv`,
`decision-table.tsv`, `full-guest/`, `kop-target-guest/`,
`map-target-guest/`, and `spin-fallback-guest/`. The guest image SHA-256 is
`290bfa776d8feb92106ecd7426152d8d6f0d9b8bd373e8afb63cc213b984bab6`.
