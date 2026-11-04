# Entire verified/unlinked gap through the shared runtime

Raw: `results/rt-gap-20261018-01/`.

Freeze all completed WK offer CSVs through0320:4,431 complete-load offers,
2,978 overlapping the checked3,322-name linked union, and1,453 unlinked.
All1,453 source units and writer tables are present and materialize through
`python3 tools/rt.py intake`. No module/site filter or previous-attempt filter
removes a name. Four preparation groups of384/384/384/301 run through the
same `compile` command;all1,453 complete,171 emit and1,282 retain preparation
refusals. This is entry preparation of existing verified offers,not another
whole-image compiler/verifier census.

| Named activation | Offers | Emitted | Linked here | Added at this step | Whole-image union |
|---|---:|---:|---:|---:|---:|
| Batch01 |384|13|4|4|3,326|
| Batch02 |384|59|13|13|3,339|
| Combined entire gap |1,453|171|42|25|3,364|

Each row has separate native/compiled KVM boots through `tools/rt.py batch`.
The final row offers all171 emitted entries at one switch point,not a sampled
subset. It links42 together, unlinks them, restores them with rollback, and
returns all42 to native. Its210 decoded entry-word checks match. Each pair
passes3,216 deterministic file/pipe/memfd/copy checks,9,648 across the three
pairs. The frozen union is not3,364 simultaneous activations. A subsequent checked
readback includes14 concurrent P/SC additions, making the current whole-image
union **3,378**;all contributing tables were already committed.
[Concurrent additions](../../archive/experiments/rt-live/gap-data/concurrent.csv), [current readback](../../archive/experiments/rt-live/gap-data/current-headline.csv). These unobserved,
probe-free runs establish named publication and whole-workload equality;
individual calls, function differentials and per-call costs remain unmeasured.
[First batch](../../archive/experiments/rt-live/gap-data/batch-01/headline.csv), [second](../../archive/experiments/rt-live/gap-data/batch-02/headline.csv),
[whole gap](../../archive/experiments/rt-live/gap-data/all/headline.csv), [42 checked names](../../archive/experiments/rt-live/gap-data/all/live/functions.csv).

All1,453 names have one final outcome:42 linked,1,282 preparation refusals,
124 fresh-load refusals and5 cold-link refusals. [Every outcome](../../archive/experiments/rt-live/gap-data/all/outcomes.csv)
and [every class](../../archive/experiments/rt-live/gap-data/all/refusal-classes.csv) preserve the actual reasons.
The leading preparation classes are233 emitted argument-zero contracts,
183 entries outside live core text,165 unsupported pointer/nonscalar results,
148 register-ABI limits and114 missing trace sites. All9 load failures from the
first batch and all124 from the full gap retain their actual verifier streams;
the shared reporter reuses WK's diagnostic parser. It maps candidate logs by
the actual catalog dispatch and cold-journal records,including diagnostics
that omit the root name. No generic catalog refusal is called a verifier pass.

The largest class has real additional incoming-object requirements. A bitmap
example emits an array extent where the native formal is a scalar pointer;
trace wrappers need a typed program object where their native argument is
`void *`. Mere body admission supplies neither caller extent nor provenance.
One unused-input candidate was found;the existing scalar-argument rule's
handling of its compiler-inferred nonnull marker is the next generic repair.
Used-pointer obligations remain. The57 KOperation load refusals are correctly
relocated operation IDs lacking native-entry-context registration,not stale
source-image IDs. Loading in syscall context would not authorize native-entry
publication. No registration/filter,verifier rule/budget or KOperation changes.

The framework now exposes the existing intake utility as `tools/rt.py intake`
and checked batch extraction as `tools/rt.py report-batch`. Batch and per-task
linking remain the same named interface. The collector accepts intentionally
absent observer tables as unmeasured,while a partial observer export still
fails;the old reader had incorrectly required probes for a probe-free run.
WK discovers nested named batch receipts without adding cohort totals.

The earlier failed `will_become_orphaned_pgrp` object remains in the existing
fault ledger. The newly emitted object differs from that exact failed version;
none of the current171 objects matches an old failed digest. Current linking
and workload equality do not clear that old fault or establish an individual
function differential. Exact readback remains raw.

All six runtime boots use the preceding file replay's L1-capable Linux7.1.8#6,
bzImage SHA256`3d95e1249585bbca18e57c969cce8fa9687302404af4ab69c64b2ad4f2d15f2b`,
4 vCPUs/2GiB, LLVM/Clang18.1.3 compiler/entry tools and the unchanged limits.
Source image BTF is WK's recorded runtime358 image. No standalone component
runner or timing study is added. Independent journals do not establish an
atomic module switch,arbitrary in-flight retirement or joint data/effect
rollback. PoCs5/6 remain unaccepted. The earlier pushed file-replay build/raw
were retired before this gap work;the current RT build stays below3GiB and
retires after the corresponding archives,analysis and CSVs are pushed.


After `6c1620bd7` pushed the complete gap evidence,retirement removes58,504
expanded files/994,234,368 summed allocated path bytes (not measured net freed
space). Both archives retain their SHA256 values. Post-deletion shared report
readback reproduces every CSV for both initial batches and the complete gap,
and all6 serial streams remain readable. The old gap build is gone;only the
separate unused-input repair build remains. [Retirement](../../archive/experiments/rt-live/gap-data/retirement.csv).
