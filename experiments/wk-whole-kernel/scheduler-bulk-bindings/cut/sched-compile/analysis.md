# kernel/sched: complete compiler checkpoint

**814/827 originals compiled;13 compiler failures. Own-body admission and closure remain pending in this checkpoint.** [Every function and named compile delta](functions-01.csv), [cause-first compiler classes](causes.csv), [counts/cache restores](counts.csv). The complete named cohort is required; a prefix cannot replace its denominator.

Against `no baseline`: None compile gains,None losses. 0 rows restore terminal compilation receipts; this is not a count of all stage-cache hits or saved time. Recorded identities determine which compiler and registered boundary inputs changed; this pair alone does not isolate one compiler rule. Actual later-stage/verifier results will supersede this compiler-only extract. Native bodies receive no eBPF credit, and missing real callees will remain dependency obligations rather than placeholders.

Raw: `results/wk-scheduler-bulk-bindings-20261017T184208Z/sched/root-compile-checkpoint.json.gz` and the adjacent compressed compiler logs. This extractor adds zero compiler/KVM calls and copies no canonical input. This scoped batch continues beyond root compilation. The snapshot predates verifier joining, so it does not infer admission, closure, real-entry execution, or per-call costs. The dependency row is explicitly pending rather than zero.

[Host readback](readback.csv) regenerates all three data CSVs byte-for-byte (the analysis includes later annotations) from the compressed complete checkpoint,with zero new compiler/KVM calls. The compressed readback receipt remains next to that checkpoint.

The [descriptive prior-cut comparison](compile-delta.csv) joins the exact same827 original names against `wk-sched-compiler-refresh-20261017T043830Z`:814 before/814 now,0 compilation gains and0 losses. The compiler and image/native boundary differ;this is not isolated rule attribution,and own-body/closure deltas remain pending.
