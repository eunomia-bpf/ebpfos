# A macro edit retained its obsolete body

A partial macro replacement can leave the old continued body outside the revised definition. The resulting compiler errors stop a native control before it can test instruction behavior.

## What happened

On 2026-10-10 [3e9f224af](https://github.com/eunomia-bpf/ebpfos/commit/3e9f224af) recorded the failed initial build and corrected negation probe; its separate [build extract](../history/data/px3-negation-complement-carry-20261010-01.md) retains the setup outcome.

The [first negation control](../history/data/px3-negation-complement-carry-20261010-01.md) retained both the revised macro and an obsolete body fragment. GCC 13.3.0 rejected the native probe before KVM; the compressed source and compiler diagnostics preserve that failed attempt. This is a build failure, not an instruction comparison or verifier rejection.

## Root cause

The retained source replacement did not consume the complete old continued definition. Its compiler diagnostics reflect malformed fixture source, not a failed arithmetic hypothesis. Raw `results/px3-negation-complement-carry-20261010-01/` and the [published analysis](../history/data/px3-negation-complement-carry-20261010-01.md) retain the original source and failed build; the separate `02` run supplies execution.

## Options and trade-offs

Editing the entire continued definition makes its boundary reviewable at low effort. Keeping duplicated inline assembly in every case would avoid macro continuation edits but increase fixture maintenance and drift. Suppressing diagnostics or treating the failed build as a tested instruction would invalidate the evidence. This is native test-source preparation; Linux product semantics, stock acceptance and runtime performance are unchanged. Correct source controls support [Design Measurement](../../docs/design.md), while product transformation remains in C++ compiler passes.

## Decision and rule location

The corrected [negation prototype](../../experiments/proto/archive/native-abi/negation-complement-carry/analysis.md) owns the fixture repair; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution evidence. The [negation lesson](negation-expansion-complements-carry-flags.md) owns the measured arithmetic/flag requirement. No product rule is derived from the failed host build.

## Notice it early

Inspect the complete macro and continuation boundary, including text immediately after the new definition. Require a successful build before interpreting instruction results, and retain failed source separately from a corrected executed attempt.

## Related lessons

[Negation's carry flags](negation-expansion-complements-carry-flags.md), [scoped source extraction](scoped-unit-selection.md), [post-guest schema failure](extract-schema-omitted-setup-fields.md).
