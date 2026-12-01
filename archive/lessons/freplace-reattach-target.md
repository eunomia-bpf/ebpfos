# A replacement's initial attachment target was not reusable implicitly

## What happened

In the [active helper prototype](../experiments/proto/archive/runtime/active-helper-rebind/analysis.md),
`bpf_program__attach_freplace(ext, 0, nullptr)` attached once and detached
successfully, then refused the same program's next attachment with `-EINVAL`.
Two compiled mixed-version cases ran before controller exit 14. Raw:
`results/proto-active-helper-rebind-20261011-02/compiled/control.log.gz` and
`cases.csv.gz`; the [attempt/case extracts](../experiments/proto/archive/runtime/active-helper-rebind/analysis.md)
retain the partial run.

## Root cause

Libbpf's no-target form uses `raw_tracepoint_open` compatibility attachment.
The initial loaded destination is not a permanent implicit binding. The current
kernel's `bpf_tracing_prog_attach` clears `aux->dst_prog` and `dst_trampoline`
after attaching. That source explains the observed failure; it is not a new
execution result on the current pinned kernel.

## Options and trade-offs

Passing the target program FD and `version_step` on every call selects libbpf's
`BPF_LINK_CREATE` path. On the same measured image, it completes all 32 alternating
changes with zero publication errors and unchanged BPF code sizes. Reloading
the extension each time could avoid relying on reused attachment state, but
adds load work and was not measured in that prototype. Assuming the original destination
survives detach conceals a real API failure. Neither approach supplies whole-call
consistency or code retirement by itself.

## Decision and rule location

The explicit target belongs to the prototype controller. [Design P5](../../docs/design.md)
requires correctly bound replacements; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires
honest refusal and execution evidence. No new product gate is introduced.

## Notice it early

Exercise attach, detach and reattach on the same loaded program; a successful
first attachment does not establish the repeated publication path.

## Related lessons

[Mutable static-call bindings](static-call-bindings.md),
[Publication and retirement](px1-rcu-publication-retirement.md).

The [October20 WK witnessed replacement comparison/CSV](../experiments/eval/witnessed-replacement-20261020/analysis.md) repeats the implicit-target failure: three source functions attach once, then reject reuse with `-EINVAL`. Its corrected fresh-load recipe completes192 attach/detach pairs across four KVM boots and589824 matching native/BPF requests. Load, attachment and detach times are recorded separately from per-call windows. This measures the reload option, not explicit-target reuse or compiled-runtime publication. Raw attempts remain under `results/wk-witnessed-replacement-20261020-{02,03}/`.
