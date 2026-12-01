# A serializer fixture expected metadata the extractor did not copy

A downstream serialization control cannot demand arbitrary metadata that its existing extractor never retained. The initial fresh-context fixture failed on that expectation, before it could distinguish metadata lost by the candidate serializer from metadata outside the upstream extraction contract.

## What happened

On 2026-10-10, [4daa068c](https://github.com/eunomia-bpf/ebpfos/commit/4daa068c07bbaf4786f97c86e3334848cda18971) published the original fixture failure and corrected host comparison. The first fixture expected arbitrary global metadata not copied by the pre-existing extractor. The corrected fixture uses its supported `ebpfos.percpu.source` storage attachment and a debug-version module flag, retaining source instruction/return contracts, attributes and used metadata. It reproduces the old unused-kind miss, checks stable normalized bytes, and confirms changing a retained source contract changes input bytes. [Analysis and CSV](../history/wk-runs/wk-20261010T110731Z-unit-context.md), [actual fixture](../../tools/componentizer/whole_kernel/test_unit_context.py).

Raw `results/wk-20261010T110731Z/unit-context/` retains original/final diagnostic logs, sources and audits. Eight existing extractor controls pass; the selected actual-unit comparison and sample compiler-cache replay supply separate host results. Neither fixture failure nor the later readback is a verifier rejection or KVM execution. The separate bare-llc native-instrumentation failure remains in its existing lesson. [Published limits](../history/wk-runs/wk-20261010T110731Z-unit-context.md).

## Root cause

The initial oracle conflated extractor retention with downstream serializer preservation. A missing unsupported attachment could not isolate a regression introduced by fresh-context serialization. The analysis identifies that diagnostic cause; it supplies no evidence of a candidate deleting a supported Linux contract.

## Options and trade-offs

Testing supported retained metadata makes the comparison discriminating at small fixture effort. Expanding extraction to arbitrary global metadata would require additional source-contract analysis and controls, outside this serializer repair. Weakening the assertion to ignore all metadata would be easier but could conceal deletion of real ABI, storage or instruction contracts. The chosen fixture retains changed-used-metadata negatives and output equality under [Design P2/P4/P9](../../docs/design.md), without adding stock checks. Fixture effort and selected host results establish no runtime speed or admission gain.

## Decision and rule location

The corrected fixture lives in [test_unit_context.py](../../tools/componentizer/whole_kernel/test_unit_context.py). [Design Compilation](../../docs/design.md) owns faithful source contracts; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns truthful diagnostic/execution scope. The preserved original failure is not reclassified as a failed Linux compilation.

## Notice it early

Run the proposed oracle through the unchanged upstream extractor first. Check supported source/storage attachments, then vary an unrelated kind and an actual retained contract separately. Keep failed fixture assumptions alongside the final result rather than attributing every missing attachment to the new stage.

## Related lessons

[Context-kind cache misses](context-metadata-kind-cache-invalidation.md), [native instrumentation](native-instrumentation-on-bpf-target.md), [prepared baseline scope](candidate-preparation-changed-baseline.md), [debug attachment cloning](cloned-retained-debug-scopes.md).

## Recurrence: an actual upstream declaration contract was missing

The [2026-10-11 selected CORE readback](../archive/experiments/sc-static-calls/GLOBAL-CONTRACTS-20261011.md) establishes an upstream extraction bug separately from the historical serializer fixture: WK's prepared `hrtimer_bases` and `__perf_regs` declarations carry their per-CPU symbol contracts, but unchanged extraction drops them. The existing control was extended only after this real source loss was observed. Baseline and candidate use the same frozen inputs; both serializers preserve the candidate's retained contracts. Aggregate metadata deletion by dead-global cleanup is recorded in the existing [liveness lesson](license-load-metadata.md). No verifier gain or runtime behavior is inferred from this host control.
