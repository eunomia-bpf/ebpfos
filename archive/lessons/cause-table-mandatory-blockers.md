# A page cutoff hid required low-frequency failure causes

A compact cause table can omit important compiler, opcode or dependency blockers when it selects only the highest-frequency rows. The underlying ranking remains correct, yet the published page no longer describes all required failure classes.

## What happened

On 2026-10-10 [7bc762ed](https://github.com/eunomia-bpf/ebpfos/commit/7bc762ed) added `test_page_preserves_required_low_frequency_causes_in_rank_order`. Its report control placed inline assembly, unimplemented opcode and dependency-not-compiled below twenty other causes. Page selection retained those rows in original rank order, while the compressed summary retained every cause and idiom/diagnostic breakdown. [The committed diff](https://github.com/eunomia-bpf/ebpfos/commit/7bc762ed) and WK’s retained report/test source record the change.

This is a reporting control, not a new compiler/verifier outcome. This workstream inspected it without rerunning the suite.

## Root cause

Frequency-only page selection discarded required low-frequency rows even though the complete cause ranking retained them.

## Options and trade-offs

Publishing every detail would defeat the existing compact-report convention. Pure top-N selection is simple but hides known blocker classes. Retaining required rows in their original ranking plus linking the full compressed table costs a small reporting rule and preserves both cause order and scope. It does not change Linux semantics, stock verification or measured performance; the diagnostic changes must not count as new admissions.

## Decision and rule location

[Implementation Reports and Headline](../../docs/implementation.md) own compact whole-image reporting; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failures. The WK page-selection control addresses a concrete omission without adding a compiler admission gate.

## Notice it early

Populate a report with enough larger causes to push required classes below its cutoff; compare the page with the full compressed cause table.

## Related lessons

[failure cause clustering](failure-cause-clustering.md), [report timing page budget](report-timing-page-budget.md), [global verification attribution](global-verification-attribution.md).
