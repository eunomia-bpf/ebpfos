# BTF did not imply an fexit attachment site existed

Type metadata alone does not establish that a kernel function supports the requested tracing attachment.

## What happened

The 2026-07-31 record in [0908b3f6](https://github.com/eunomia-bpf/ebpfos/commit/0908b3f6) reports KVM fexit attachment returning EBUSY before the target-retirement litmus. `CONFIG_FUNCTION_TRACER` was unset and disassembly lacked a patch site. [The record](https://github.com/eunomia-bpf/ebpfos/blob/0908b3f6/docs/tmp/2026-07-31-rq3-target-lifetime-preflight02-03-attach-failure-and-kprobe-repair.md) distinguishes that failed guest from an earlier launcher timeout.

## Root cause

The test assumed BTF plus BPF events implied function-tracer trampoline support.

## Options and trade-offs

Enabling the tracer would change the measured kernel. Paired kprobe/kretprobe instrumentation used existing support and captured the exact reader arguments/result before caller resumption, at more probe effort. It preserved the intended RCU event point without changing Linux or stock verification. These are historical observation routes, not current native/eBPF substitution mechanisms.

## Decision and rule location

The historical litmus changed instrumentation; [AGENTS.md](../../AGENTS.md) owns honest failed attachment and [design](../design.md) excludes transitional replacement routes.

## Notice it early

Inspect the configured tracer option and actual entry disassembly; record load and attachment as separate outcomes.

## Related lessons

[substitution hooks](substitution-hooks.md), [workload oracle boundaries](workload-oracle-boundaries.md).
