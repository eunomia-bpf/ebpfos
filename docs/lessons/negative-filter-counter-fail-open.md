# A registry counter error could bypass required dispatch

A zero counter can enable a fast-path rejection only when it faithfully means no applicable registry entries. Overflow or underflow that wraps to zero can silently skip required policy behavior.

## What happened

The [July 27 parent-filter implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-implementation.md) records review correcting fail-open counter handling in the global parent filter. The [design](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-design.md) requires false positives to retain ordinary dispatch and forbids stable false negatives after acknowledged updates. Counter overflow or invariant failure saturates to a conservative nonzero value. The committed normal and statistics-enabled KVM preflights live at `results/experiments/fxmark-rq2-preflight/20260727T-parent-fast-path-8fd1fb52f-normal/` and `...-stats/`; captured regressions reported no underflow evidence. No overflow fault-injection execution is claimed.

## Root cause

The optimization depended on summary counters authorizing a negative shortcut. Review identified that abnormal arithmetic must not turn a live registry into apparent emptiness; no executed wraparound is reported.

## Options and trade-offs

Saturating to nonzero preserves applicable dispatch at the cost of retaining extra work after a counter fault. Exact accounting is faster when valid and needs lifecycle correctness. Removing the shortcut avoids this summary invariant but returns per-component dispatch cost. A broader authorization decision must still use authoritative owner and scope data. This native filter fact supplies neither stock BPF acceptance nor current compiled replacement; preserving Linux semantics takes priority over the shortcut.

## Decision and rule location

[AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md) owns actual safety and honest scope; [design Safety and Execution](../design.md) owns compiled context, lifetime and replacement. The namei implementation was retired; this record supplies no present stock compiler completion.

## Notice it early

Write down what zero permits before optimizing with a counter. Exercise duplicate registration, detach, teardown and exceptional arithmetic; distinguish conservative excess work from skipped required behavior.
