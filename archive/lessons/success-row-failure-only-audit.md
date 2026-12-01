# A failure-only audit could not describe a successful stock load

A reporter written from rejected examples can assume every row has failure fields and a failure cause. When a real load admits, those assumptions can make the host audit fail after complete guest evidence already exists.

## What happened

On 2026-10-10 [ffb9aceb](https://github.com/eunomia-bpf/ebpfos/commit/ffb9acebc) published the RDSEED compilation-gain checkpoint. The independent host audit first expected failure-only `dependency_status`, then passed an admitted row to failure-only cause normalization. Both errors and original scripts were retained; the corrected audit handles success separately and excludes admitted rows from failure clustering. [Analysis and CSV](../history/wk-runs/wk-gains-20261010T053749Z.md) cite `results/wk-gains-20261010T053749Z/`. The unchanged real canonical stock KVM triplet admits the named global `bpf_ebpfos_x86_rdseed64`, loader rc 0, 27 processed instructions. The 5.235268-second stock phase is separate from audit/reporting. No entry executes and the corrected host audit does not rerun KVM.

On October 11, the [completed C6 named-gradient readback/CSV](../history/wk-runs/wk-20261011T115921Z-completed-name-delta.md) assumed the historical table always supplied `verifier_class`. The saved source and reproduced `KeyError` show this optional diagnostic is absent on some older rows. Keeping missing diagnostics absent while requiring the actual three verdict flags reproduces +31 compiled/+18 own-body/+18 closed, with no losses, across the same 20,965 names. Seventeen named admission gains were previously unchecked; only one had a prior own-body rejection. An absent diagnostic is neither a rejection nor admission, and a gained admission need not repair a previously checked body. Both partial failed projections remain compressed beside the corrected readback; no KVM rerun follows from the host correction.

The October 26 [32-object
pilot](../../experiments/archive/wk/wk-ready-verification-20261026-pilot/analysis.md) summary
inferred that its 14 cached verdicts were its 14 admissions. The unchanged per-function
rows show 13 cached admissions, one cached unresolved-symbol failure and one fresh
own-body success, loglevel. That fresh body has a separate complete-load
pointer-provenance failure, so only 13 complete loads succeed. The corrected summary
joins admitted, verdict_cached and load_verification independently; the
source/loader/image and cumulative 14-own-body/13-complete-load totals stay unchanged.
No compiler or KVM rerun is needed. Raw correction:
`results/wk-ready-verification-20261026-pilot/summary-correction.json.gz`.

## Root cause

The preceding selection had negative outcomes; its assumed failure schema did not apply to an admitted row. The [checkpoint analysis](../history/wk-runs/wk-gains-20261010T053749Z.md) identifies both failures directly. Absence of a failure field is not proof of missing source dependencies, and a successful verdict has no rejection cause to normalize.

## Options and trade-offs

Adding dummy failure fields would conceal outcome meaning. Counting the audit crash as a verifier rejection would misreport actual stock evidence. Explicit success/failure/not-checked handling costs small reporting effort and preserves the complete triplet, warning and named-body attribution. Re-auditing saved evidence avoids unnecessary guest work. This changes no Linux behavior, verifier acceptance or runtime performance; it fits [Design Measurement](../../docs/design.md). A successful body check still does not imply whole-image closure or execution.

## Decision and rule location

The retained checkpoint's `audit-review.py.gz` owns the corrected diagnostic audit; [WK reporting](../../tools/eval/whole_image/report.py) owns failure normalization. [Design Measurement](../../docs/design.md) and [Implementation Headline](../../docs/implementation.md) own actual verdict and cohort scope. No new product gate follows.

## Notice it early

Exercise reporting on admitted, rejected and not-checked rows, including absent failure-only fields. Join the actual JSON/verifier/libbpf record before assigning a cause. Keep host audit failures separate from guest syscall outcomes and repair from saved complete observations.

## Related lessons

[Partial cohort scope](partial-stock-cohort-scope.md), [own-body attribution](global-verification-attribution.md), [outcome columns](result-outcome-column-selection.md), [host versus guest failures](../../docs/dev/lessons/px2-prototype-helper-import-shadowing.md).
