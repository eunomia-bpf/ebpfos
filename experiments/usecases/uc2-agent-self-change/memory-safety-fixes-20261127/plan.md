# RQ5 item12: memory-safety before/after components

Coordinator2026-11-27T17:19/17:20Z directs this set before further agent-loop
versions. RQ5: which versions does final ordinary verification admit/refuse,
and does refusal correspond to the real memory-safety fault? Old103 pairs
have zero refused-before/admitted-after; the11 pairs with admitted fixes also
admit the old version. Repeating that set cannot answer whether selection by
actual memory-safety bug class changes this result. Role: supporting safety
evidence,testing the strongest gap in the current real-bug evidence.

Use pinned upstream Linux commits with Fixes tags and reported OOB read/write,
NULL/freed-pointer accesses. Search corpus/patches and exclusions are retained;
this is a selected corpus,not exhaustive prevalence. selected-pairs.csv is
fixed before any producer/admission result:27 fixes/40 function pairs expected
(actual CSV is authoritative). Every root is in the image's31692 prepared
definitions. Item6 observed sample sets were consulted; missing samples mean
not observed,not unreachable. No case is selected for an expected verdict.

Baseline is each real before-fix function; treatment is the upstream fixed
function. The pinned patch/report defines the fault independently of our
verifier. Strict zero-fuzz shared projection on actual c642 checkout supplies
both configured sides when compatible. Explicit patch direction fix38d1f17143
prevents --batch silently reversing labels; initial screening outputs remain
invalid and retained. Two incompatible full-file contexts instead use exact
parent/fix function bodies inserted through existing prepare.py definitions
in the configured TU. Compile/API/layout mismatches stay producer failures,
never verifier refusals. Incompatible patches/unbuilt functions and test-only
or outside-kind reports stay screening exclusions,not clean safety verdicts.

Only existing source_proposal/single-component producer and existing item19
normal verify-only/site path on frozen Native c642 kernel/image/toolchain.
No new verifier,grant,provider,runtime check,image build or unsafe version
publication/execution. Source metadata and all coupled patch files are retained.
No custom verdict/promotion interface; ordinary CSV/Markdown and existing raw
outputs. Producer stages use their existing parallel unit workers; independent
before/after inputs may run concurrently. Load every produced pair through the
existing final verifier,retaining full ordinary control and diagnostics.

Primary result is the full paired transition table: refused-before/admitted-
after,both admitted,both refused,reverse transition,and missing/incomplete/
producer/import failures separately. For every function pair report both
verdicts/refusal text,exact first diagnostic PC/source context,and whether it
names the independently identified faulting access (yes/no/unknown with reason).
An unrelated entry rejection is not detection of the Linux bug; verbose log
collection success is not admission. Missing logs or truncated diagnostics are
unknown,not safety. No performance metric,statistical threshold or new gate.

Positive transition with fault-site correspondence supports this limited
bug-class claim; both admitted bounds verifier coverage; unrelated same entry
refusal bounds accessibility; incomplete production/loading is inconclusive.
No outcome rewrites the paper's central thesis. Retain all selected rows and
failures; do not replace them with easier cases after seeing verdicts.
Fresh plan review precedes production; smallest actual pair is preflight and
remains in the full matrix. Complete every selected pair,then fresh independent
result review. Return to the retained agent loop afterwards. Paper paused.

Runnable producer: `python3 experiments/usecases/uc2-agent-self-change/memory-safety-fixes-20261127/produce.py` uses existing source_proposal.prepare with source=current logical TU,old/new overlay,original=False and codegen_options=() on both sides. No original-site relaxation is granted to either changed half. It groups roots from the same commit/TU and retains producer failures per side; existing item19 normal replay is separate. Smallest source pair MS031/ext4_group_desc_csum is the real preflight,then all fixed CSV rows including failures remain in the matrix. No original image rebuild.

Use `produce.py --pairs MS031` for the one real preflight. The full matrix then
selects the other 39 CSV IDs through the same optional selector, without
repeating the completed preflight. preparation.json joins all retained group
records. A producer preflight is not a verifier verdict or execution result.
