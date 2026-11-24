# Stock Linux application table on will (RQ6)

Job1395/trial1795535536030144690 runs16:08:46–16:40:41 UTC and returns0.
All four original runners complete ten arms each:40 completed KVM arms.
Readers1401–1404 also return0. They reuse the existing single-image/paired
results reader; the service reader now accepts the saved single-image arms
without fabricating a pair. All raw archives, commands, metrics, host
observations and guest descriptions are retained here; transport.json lists
expanded/staging data that remain in the original raw directories.

## Setup and single-base transition

The official Ubuntu mainline prebuilt7.1.8-070108-generic boot member
(17,478,144B) replaces only inputs/native.bzImage at16:08:52. Actual uname
and system/release in all40 guests confirm that release, with build string
#202608091934 SMP PREEMPT_DYNAMIC Tue Aug18 03:49:01 UTC2026.
The retained c642 Native vmlinux/config/source metadata are not stock boot
identity. The inherited `native` arm label names the storage slot only;
all results here are stock Linux. Definition-programs metadata from c642
is not coverage or evidence of eBPFOS code executing in stock guests.

The existing rootfs/application payloads,2048MiB/4vCPU,CPU0–3 pinning,
5s warmup,30s wrk/pgbench windows,one million SET/GET requests and installed
libbpf compilation workload are unchanged. Ten userland libbpf builds are
workload executions. No kernel,image,toolchain,component or producer build
runs: image CC/LD/AR0/0/0,producer0. Only the matching prebuilt overlay
module is loaded for the compilation data disk; no module is compiled.

The controller creates the restore request at16:40:40, and the coordinator
restores the sole c642 Native slot. Native-slot-restored-20261124T1642Z.marker
records byte-identical cmp against the off-Workspace archive. The restored
slot is5,006,336B and the sole source tree remains c6426300d832. Component
preparation1400 starts only after that restore observation. No second stock
source/build/base is retained in the Workspace.

## Results

Each cell is a median across the ten arm measurements; ranges retain every
arm. The p99 column is the median of each arm's p99, not a pooled p99.

|Workload|Metric|Median|Minimum–maximum|
|---|---|---:|---:|
|nginx|requests/s|43550.24|40998.08–50959.11|
|nginx|p99 ms|3.835|3.26–5.41|
|PostgreSQL|transactions/s|3469.4805175|3153.180284–3836.686132|
|PostgreSQL|average latency ms|4.6125|4.17–5.074|
|PostgreSQL|p99 ms|22.4435|20.475–25.345|
|Redis GET|requests/s|37343.395|35038.54–38426.07|
|Redis GET|p99 ms|4.007|3.839–4.431|
|Redis SET|requests/s|31577.1|30491.52–33018.56|
|Redis SET|p99 ms|4.535|4.303–4.631|
|libbpf|wall seconds|6.2060187345|5.939136494–6.428600747|

All ten compilation arms have return0, ELF validation0 and a1,975,704B
library. All nginx connect/read/write/timeout/HTTP error counters are0.
The original service outputs and metrics preserve PostgreSQL/Redis checks.
All40 retained kernel logs have0 observed OOM kills,BUG or Oops lines.
This is the requested stock cohort, not a component publication experiment.

## Runtime state and attribution limits

System-observations.csv records every captured field and its read rc/stderr
for each arm. All40 report clocksource tsc. Spectre-v1 reports usercopy/swapgs
barriers and __user pointer sanitization; Spectre-v2 reports Retpolines,
conditional IBPB and disabled STIBP; speculative-store-bypass mitigation is
prctl-selected. The selected dynamic preemption mode remains unobserved:
/sys/kernel/debug/sched/preempt is absent (read rc1). PREEMPT_DYNAMIC in
uname/config does not supply that selection. Likewise an absent realtime
sysfs record is retained as a failed read, not a mode assertion.

This cohort overlaps AOT verifier replay1331 until16:26:32; it is not a
quiet-host cohort. Across40 arms, per-arm host load1 maxima range4.23–14.8
and cumulative vCPU runqueue wait ranges35.63338–4574.94544ms. Host streams,
per-arm windows and wait values remain explicit. The prebuilt configuration
also differs materially from c642 (parent config-differences.csv), including
compiler,mitigations,preemption,THP and enabled facilities. These absolute
values compare configured systems; they establish no isolated compiler or
verifier cost and no ratio against the old phobos measurements.

The stock run and Native restoration are complete. After local case3
qualification and its40 timed arms, item26 will supply the planned quiet
Native/AOT table under the existing settings. No frozen paper is edited.
