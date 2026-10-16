# kernel/sched: complete compiler checkpoint

**778/827 originals compiled;49 compiler failures. Own-body admission and closure remain pending in this checkpoint.** [Every function and named compile delta](functions-01.csv), [cause-first compiler classes](causes.csv), [counts/cache restores](counts.csv). The complete named cohort is required; a prefix cannot replace its denominator.

Against `wk-sched-compiler-refresh-20261015T225224Z`: 119 compile gains,3 losses. 0 rows restore terminal compilation receipts; this is not a count of all stage-cache hits or saved time. Recorded identities determine which compiler and registered boundary inputs changed; this pair alone does not isolate one compiler rule. Actual later-stage/verifier results will supersede this compiler-only extract. Native bodies receive no eBPF credit, and missing real callees will remain dependency obligations rather than placeholders.

Raw: `results/wk-sched-compiler-refresh-20261016T000746Z/sched/root-compile-checkpoint.json.gz` and the adjacent compressed compiler logs. This extractor adds zero compiler/KVM calls and copies no canonical input. The existing whole-image and scoped batches continue. The snapshot predates verifier joining, so it does not infer admission, closure, real-entry execution, or per-call costs. The dependency row is explicitly pending rather than zero.
