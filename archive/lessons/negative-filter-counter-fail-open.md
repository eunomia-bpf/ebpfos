# A registry counter error could bypass required dispatch

A zero counter can enable a fast-path rejection only when it faithfully means no applicable registry entries. Overflow or underflow that wraps to zero can silently skip required policy behavior.

## What happened

The [July 27 parent-filter implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-implementation.md) records review correcting fail-open counter handling in the global parent filter. The [design](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-design.md) requires false positives to retain ordinary dispatch and forbids stable false negatives after acknowledged updates. Counter overflow or invariant failure saturates to a conservative nonzero value. The committed normal and statistics-enabled KVM preflights live at `results/experiments/fxmark-rq2-preflight/20260727T-parent-fast-path-8fd1fb52f-normal/` and `...-stats/`; captured regressions reported no underflow evidence. No overflow fault-injection execution is claimed.

The [July 27 design](https://github.com/eunomia-bpf/ebpfos/blob/205e73af/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-design.md) makes the permitted conservatism concrete: exact keys are mount-plus-dentry identities, detached exact scopes remain indexed to avoid reusing removed RCU nodes during rapid reattachment, and any active global owner sends every parent through ordinary dispatch. The [July 27 implementation](https://github.com/eunomia-bpf/ebpfos/blob/205e73af/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-implementation.md) specifies saturation to `UINT_MAX`, rather than wrapping to zero. A positive filter result still requires the effective cgroup owner, its scope and its BPF array; it is not permission to execute another owner's policy. Publication orders global-to-exact as new nodes, scope pointer, then decrement of the global count; exact-to-global increments the global count before publishing the scope and removing old nodes. Sequence retries cover an overlapping publication. These are historical design/implementation contracts, not fresh executions of every transition.

## Root cause

The optimization depended on summary counters authorizing a negative shortcut. Review identified that abnormal arithmetic must not turn a live registry into apparent emptiness; no executed wraparound is reported.

## Options and trade-offs

Saturating to nonzero preserves applicable dispatch at the cost of retaining extra work after a counter fault. Exact accounting is faster when valid and needs lifecycle correctness. Removing the shortcut avoids this summary invariant but returns per-component dispatch cost. Retaining detached nodes simplifies lifetime at the cost of unnecessary hash matches; removing them on every detach needs safe reinsertion or fresh storage. A global owner sacrifices the shortcut system-wide. The [July 27 design](https://github.com/eunomia-bpf/ebpfos/blob/205e73af/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-design.md) records those choices, but isolates no cost for saturation or retained nodes. A broader authorization decision must still use authoritative owner and scope data. This native filter fact supplies neither stock BPF acceptance nor current compiled replacement; preserving Linux semantics takes priority over the shortcut.

## Decision and rule location

[AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md) owns actual safety and honest scope; [design Safety and Execution](../../docs/design.md) owns compiled context, lifetime and replacement. The namei implementation was retired; this record supplies no present stock compiler completion. Exceptional arithmetic injection and generic cgroup OOM-purge controls remain open historical evidence gaps in the [July 27 implementation](https://github.com/eunomia-bpf/ebpfos/blob/205e73af/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-implementation.md); they are not current compiler failures. Preserve source owner/lifetime behavior when compiling it, rather than adopting this optional native filter as the current runtime architecture.

## Notice it early

Write down what zero permits before optimizing with a counter. Exercise duplicate registration, detach, teardown and exceptional arithmetic; distinguish conservative excess work from skipped required behavior.
