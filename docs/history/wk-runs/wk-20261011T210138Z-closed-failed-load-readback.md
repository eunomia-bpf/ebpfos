# Named bodies before a later failed load

Raw: `results/wk-20261011T210138Z/closed-failed-load-readback/`. [CSV extract](wk-20261011T210138Z-closed-failed-load-readback.csv).

The completed full table has 13 closure-complete original roots whose own load later fails. The corrected host readback recovers exact prepared ELFs for 12 and recomputes their full ELF/image/BTF/actual-loader/protocol verdict keys against the actual parent rows. All 20 loaded global-body instances, excluding the measurement entry, have named admission in each corresponding saved verdict. Thus a later whole-load failure does not erase these own/global-body successes. No table, verdict or full count changes.

`reg_bounds_sync` lacks the optional terminal `preparation_cache_key`; this control makes no ELF/global-set claim for that thirteenth row. Its existing own-body/closure rows remain reported by the full run's separate audit. The initial control incorrectly indexed that optional field and stopped with `KeyError` after seven recovered objects. `initial.py.gz`, `initial.log.gz` and its exit record retain the executed failure. The corrected control records missing evidence explicitly rather than inventing an empty object or inferring helper admission. `final.py.gz`, `final.log.gz` and `result.json.gz` retain all 13 outcomes.

Reproduce from the repository root with `gzip -cd results/wk-20261011T210138Z/closed-failed-load-readback/final.py.gz | python3`. Frozen cache/global-name reader sources are compressed alongside it. Canonical assets are read in place. This host readback uses existing KVM verdict data and performs zero compiler or KVM calls; it supplies no fresh admission, execution, or completed rerun time. Both watchers continue separately.
