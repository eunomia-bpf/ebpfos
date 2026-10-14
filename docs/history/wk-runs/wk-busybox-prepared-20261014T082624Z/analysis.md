# Prepared BusyBox batch

This partial batch loads 128 already prepared root objects from
`results/wk-busybox-open-scope-20261014T065004Z` using its frozen compiler/loader, matching image,
four guest CPUs, 4,096 MiB and unchanged verifier limits. No source unit is
compiled or changed. The parent remains active and can reuse the exact P9
receipts; no total admission or closure result is claimed. Entries never run.
Raw: `results/wk-busybox-prepared-20261014T082624Z/`. [Key counts](counts.csv). **26/128 selected own bodies admitted**; closure remains unmeasured. Every terminal triplet and named success replays from compressed raw. [Named verdicts](functions.csv), [normalized causes/owners](causes.csv). This selection is prepared-object availability, not a representative sample or full cohort result.

The same selected roots had 22 own-body admissions in the first completed
open-boundary scope (`results/wk-busybox-open-scope-20261014/`): **+4 gained,
0 lost**. [Named changes](cohort-changes.csv): `_raw_read_lock`,
`choose_new_asid`, `cputime_adjust`, `flush_tlb_one_user`. Compiler, image and
boundary differ between these measurements; this is no isolated rule delta.
The 102 missing own-body admissions include bodies not checked after an earlier
load stop; [functions.csv](functions.csv) keeps those separate from rejection.

One real KVM batch produced all 128 terminal triplets. The post-load host audit
initially called `Cache.get`, absent from the frozen cache API. Recovery used
that snapshot's `read_packed_record` and replayed the saved triplets with zero
new guest loads: 128 exact cache receipts and all named flags match. Initial
error, corrected controller and recovery transcript remain compressed in the
raw directory. The two selection controls passed; incomplete real-callee
closures and open edges cannot enter this batch.

Independent readback recomputed each key from the unchanged parent ELF and
parent field protocol: **128/128 receipts are available for parent reuse**,
with no guest calls (`parent-reuse-audit.json.gz`).

Missing own-body admission by owner: **V 77, SC 13, U 12**. Causes are
ranked by normalized cause alone; the CSV retains explicit zero rows for
dependency-not-compiled, inline assembly and unimplemented opcode.
