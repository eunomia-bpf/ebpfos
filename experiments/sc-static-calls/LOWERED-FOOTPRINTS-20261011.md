# Lowered memory effects

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve decoded fixed scalar memory effects after KOperation lowering | Unmeasured; no immediate gain predicted | Not run; both host suites and 45 compiler controls pass |

The final paired C++ check materializes only `__schedule`,
`atomic_dec_and_mutex_lock` and `refcount_dec_and_mutex_lock` from canonical
IR, using the product instruction binder/lifter and BTF in place. Four atomic
writes keep their data spans; unknown writes fall from 16 to 12 in this
three-body scope. Only `__schedule` belongs to frozen CORE. Callback overlaps,
erased function-address values, unknown addresses and incomplete footprints
retain their effects. Instructions and memory attributes are preserved.

Other writers keep APIC/clock open. WK image binding preparation precedes
inline lowering, so this correction predicts no immediate admission gain.
WK `222602` remains 2,958 admitted / 2,737 closed; overlapping compiled-closure
ranks are APIC read 9,314 and clock read 9,310. WK acceptance and execution
remain pending.

[Key CSV](lowered-footprints-20261011.csv). Raw:
`results/sc-lowered-footprints-20261011.tar.gz` (final paired queries, captured
sources, commands, compiler/control outputs, preliminary seven-body queries,
initial failed controls and cache correction, snapshot/dependency audits and
build artifacts). Final arms share all other headers; no image batch or KVM.
