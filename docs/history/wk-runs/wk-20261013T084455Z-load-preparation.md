# Completed preparation, verification still running

Run `084455Z` has joined all **21,628 preparation tasks**. Its **18,964 compiled
bodies** partition into **17,250 load candidates**, **1,685 dependency-not-compiled
stops**, and **29 linked compiler failures**. Candidates comprise **16,792
originals and 458 auxiliaries**; the original compilation count remains
18,430/20,965. The dependency screen uses actual emitted calls and supplies no
placeholder bodies. [Key CSV](wk-20261013T084455Z-load-preparation.csv).

The [29 named preparation failures](wk-20261013T084455Z-load-preparation-failures.csv)
are all originals. Twenty-eight stop during linked refinement with LLVM's
missing direct-call debug-location diagnostic (U triage); `ebpfos_kprog_component_filter`
stops during codegen on existing KOperation emitters' unsupported stack arguments
(V ABI triage). These are host preparation failures after own-body compilation,
not verifier rejections or admission losses. The callback-refinement messages
locate a failing phase; no causal commit or metadata producer has been isolated.

Reporting now ranks the debug-location failure separately from the generic
broken-module abort and retains each full diagnostic as its breakdown. Fifty-one
host tests pass, including source-symbol/idiom-independent grouping, semantic
opcode precedence and the distinction between unchecked bodies and rejections.
An initial test incorrectly expected a nonexistent `preparation_diagnostic`
field; the corrected test exercises the retained `verifier_message` field.
No compiler, object, image or verifier semantics changed.

KVM verification is running for **17,250 candidates** with the fixed image
`533673dfcfd0`, four CPUs and 4,096 MiB. The content-keyed cache found **zero
reusable verdicts** in this changed-image context. Final original own-body,
closure-complete and BusyBox counts remain pending. Batch-console admission
counters include auxiliary and whole-load outcomes; they are not headline counts.

Raw: `results/wk-20261013T084455Z/load-preparation-readback/`, including the saved
readback, controller log, runner/report sources and actual host test output.
The calculation reads `compilation-only.jsonl.gz`, `load-dependency-refusals.json.gz`,
`verdict-cache-inputs.json.gz` and the 29 actual `link/<id>/*.gz` failures in
`results/wk-20261013T084455Z/`. Both CSVs are ordinary committed PVC files under
1 MB. Raw and load objects remain while the unchanged full batch continues.
