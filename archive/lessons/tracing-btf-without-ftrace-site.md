# BTF did not imply an fexit attachment site existed

Type metadata alone does not establish that a kernel function supports the requested tracing attachment.

## What happened

The 2026-07-31 record in [0908b3f6](https://github.com/eunomia-bpf/ebpfos/commit/0908b3f6) reports KVM fexit attachment returning EBUSY before the target-retirement litmus. `CONFIG_FUNCTION_TRACER` was unset and disassembly lacked a patch site. [The record](https://github.com/eunomia-bpf/ebpfos/blob/0908b3f6/docs/tmp/2026-07-31-rq3-target-lifetime-preflight02-03-attach-failure-and-kprobe-repair.md) distinguishes that failed guest from an earlier launcher timeout.

The [whole repaired tracing source](https://github.com/eunomia-bpf/ebpfos/blob/0908b3f6/experiments/namei_ext_target_lifetime/retirement_litmus.bpf.c) records the additional obligation created by switching attachment types: the entry probe captures x86-64 `di`/`si` arguments for the armed reader, and the return probe uses `ax`, the saved redirect address and a copied redirect state to require successful RCU resolution and a borrowed mount/dentry. Duplicate capture, wrong target, wrong reader and failed probe reads are visible errors. The [repair report](https://github.com/eunomia-bpf/ebpfos/blob/0908b3f6/docs/tmp/2026-07-31-rq3-target-lifetime-preflight02-03-attach-failure-and-kprobe-repair.md) records matching BTF register offsets and seven links, with a version-2 352-byte shared layout. Those host checks validate the chosen x86-64 observation format; they do not prove a portable ABI or runtime attachment. Later [preflight10](https://github.com/eunomia-bpf/ebpfos/blob/78344cdc/docs/tmp/2026-07-31-rq3-target-lifetime-preflight10-kcsan-negative.md) records all four retirement litmus rows passing in normal and KASAN guests, with the complete sanitizer preflight still negative.

## Root cause

The test assumed BTF plus BPF events implied function-tracer trampoline support.

## Options and trade-offs

Enabling the tracer would change the measured kernel. Paired kprobe/kretprobe instrumentation used existing support and captured the exact reader arguments/result before caller resumption, at more probe effort. It preserved the intended RCU event point without changing Linux or stock verification. The entry/return pair costs explicit register-layout and saved-argument handling that a typed fexit interface would supply directly; the cited source shows that effort. Copying a private redirect layout requires checking the tested build, rather than assuming BTF somewhere in the kernel establishes the layout used by every probe. No probe-route performance comparison was measured. These are historical observation routes, not current native/eBPF substitution mechanisms.

## Decision and rule location

The historical litmus changed instrumentation; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failed attachment and [design](../../docs/design.md) excludes transitional replacement routes.

## Notice it early

Inspect the configured tracer option and actual entry disassembly; record load and attachment as separate outcomes.

## Related lessons

[substitution hooks](substitution-hooks.md), [workload oracle boundaries](workload-oracle-boundaries.md).

## Live-loop recurrence, 2026-10-15

The [stock may_goto prototype](../experiments/proto/archive/loops/may-goto-live-loops/analysis.md) repeats all-four fexit EBUSY after successful load on the existing diagnostic image. Paired kprobe/kretprobe links succeed without changing that image: x86 di/si/dx capture source arguments and ax supplies the original result, keyed by thread and function. Three actually exercised loops then match10,568 workload results; an admitted fourth candidate with zero calls gets no execution credit. Failed links, the initial missing /bin/sh launcher, and both final boots remain compressed under `results/proto-may-goto-live-20261015-03/` through `-08/`, with adjacent attempt/workload/stress CSVs. This observation route is not a substitute for a general entry ABI or a kernel replacement result.


## Admitted scheduler body without an entry slot, October16

The [WK readback of RT281/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-151203/linked281-readback.md) independently reconciles replenish_dl_new_period's4 named safe-copy logs with0/0 program loads and cold ENOENT−2 in both compiled arms. The admitted logical body has no ftrace site and remains ineligible, outside all281 bindings, while all resident entries switch/restore. Keep full-load admission and native-entry availability in distinct columns. A JIT address/export or ENDBR/MOV prefix supplies no missing patch slot; report static jit-unlinked code without execution or call-cost credit. The existing exact no-entry class is confirmed, not an additional admission or a new linked function.

The [October20 RT task-storage batch/CSV](../experiments/rt-live/filter-batches-20261020/analysis.md) repeats the entry distinction with an L1 image that has function tracing enabled: admitted `regex_match_front` and `regex_match_end` still have no replaceable entry trace sites. Both refuse before verification/publication. All48 trace-filter controls pass through native Linux and get no compiled-call credit; the separately published task-storage check records128 actual component calls. Changing an observation attachment would not supply the missing replacement entry.
