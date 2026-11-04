# An unattached row did not establish a never-attached control

A baseline row with no program currently attached does not prove that the surrounding process or system never activated the hook. Earlier variants can change global enablement and experimental history.

## What happened

The [June 15 variant-selector report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-kvm-bench-variant-selector-implementation.md) identified that baseline rows inside the randomized five-variant process could not independently establish a never-attached, static-key-off lower bound. It added a baseline-only selection. `results/phase1/20260615T-kvm-bench-nohook-baseline-smoke-v1/` recorded seven benchmark/latency rows and zero attach rows; the full selector smoke had 35 rows and four attaches. These bounded controls show the selected collector behavior, not proof that no unrelated task anywhere in the guest enabled the hook.

## Root cause

The row’s attachment state described one interval, whereas the intended control described the whole execution history. The report directly identifies the scope gap; persistent effects require separate measurement.

## Options and trade-offs

A baseline-only process cheaply removes the collector’s own attachment history. A separately prepared guest and matched source/image expose broader state at greater run cost. Merely detaching between variants may preserve other history; assuming all timing movement comes from it is also unjustified. These controls preserve Linux semantics and stock admission, but current compiled/native performance requires comparable whole-run conditions.

## Decision and rule location

Historical diagnostics selected baseline-only explicitly and retained scope limits. [Design Measurement](../../docs/design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own the actual experiment subject.

## Notice it early

Check the entire process and guest preparation, not only the timed row. Record attachment operations and distinguish currently unattached from never attached by the measured collector.
