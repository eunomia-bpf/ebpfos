# Adding timing overflowed the compact cause-ranked report

A report update can preserve every individual number yet fail publication if it grows beyond the repository’s compact reporting format. Timing must fit without displacing the failure causes that drive compiler work.

## What happened

On 2026-10-10 [d441662f](https://github.com/eunomia-bpf/ebpfos/commit/d441662f) records a saved-full-report layout control: appending timing produced 804 words and 42 lines, exceeding the publication helper’s page limit. The repair puts timing in the existing cache paragraph, keeps cause ranks and named blockers on the page, and leaves examples and idiom/diagnostic breakdowns in the compressed summary. `results/wk-20261010T001808Z/report-layout-control.json.gz` contains explicitly synthetic timing inputs; [the layout test](../../experiments/wk-whole-kernel/test_cache.py) asserts that the populated cause table remains.

The control anticipates a publication failure; it is not evidence that the queued replay finished. This lane did not rerun it.

A second format control on 2026-10-10 found that the independently condensed WK page had 453 words but 62 physical lines because its prose was soft-wrapped. The checkpoint format check stopped before writing any change. Joining report prose while preserving heading/table lines restores the existing publication format and keeps every cause and blocker; the timing helper now performs the same normalization before adding timing. `results/wk-20261010T001808Z/report-soft-wrap-control.json.gz` retains the source page and explicitly synthetic timing control. No whole-image timing or new admission was measured by this control.

## Root cause

The completed `065157` replay also exposed stale phase prose: the captured canonical page retained “Single-plugin replay is queued” beside its measured 40.71-minute timing. The timing formatter now removes both existing queued phrases before adding the completed measurement; the full-page layout fixture includes both. The actual before/after page and host checks remain under `results/wk-20261010T065157Z/`, cited with the [comparison analysis/CSV](../history/wk-runs/wk-20261010T065157Z-comparison.md). This corrects publication text without changing the recorded timing or KVM verdicts.

The proposed timing section was appended to an already populated report rather than integrated into its existing summary space.

## Options and trade-offs

Expanding the page is easy but conflicts with the existing short-report requirement. Dropping cause rows would save space at the cost of the core work ranking. Reusing the cache paragraph and linking detailed compressed evidence costs editorial effort and preserves both timing scope and actionable causes. It does not change stock verification, Linux semantics or measured performance; synthetic layout data must not become real timing evidence.

## Decision and rule location

[Implementation Reports](../implementation.md) owns the one-page reporting convention; [AGENTS.md](../../AGENTS.md) owns honest measured versus synthetic evidence. This records an observed layout problem rather than adding a new publication gate.

## Notice it early

The separate [inherited-timing lesson](repeated-report-inherited-timing.md)
records the October 10 duplicate annotation and idempotent formatter repair;
that reporting failure supplied no new elapsed replay time.

Apply an addition to the full saved report, including its largest cause table, before publishing it. Keep synthetic controls visibly separate from measured results.

## Related lessons

[offline cache validity](offline-cache-validity.md), [whole image course correction](whole-image-course-correction.md), [failure cause clustering](failure-cause-clustering.md).
