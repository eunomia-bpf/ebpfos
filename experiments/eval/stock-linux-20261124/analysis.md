# Stock prebuilt Linux comparison (RQ6)

Current result: [results-1395/analysis.md](results-1395/analysis.md) records
the completed40-arm stock cohort and cmp-confirmed Native restoration.
Preparation statements below retain the earlier input history.

## Archive and scope

The official [Ubuntu mainline v7.1.8 archive](https://kernel.ubuntu.com/mainline/v7.1.8/)
lists a successful amd64 build at archive commit61ff1f7fdc67, package version
7.1.8-070108.202608091934 and release7.1.8-070108-generic. Exact image,
modules and headers URLs are in config.json. HEAD returns200 for both
image (17,510,592B) and modules (170,322,112B). This is Ubuntu's mainline
test build, not an upstream kernel.org distributed binary or a kernel with
our Native configuration. The index also records a self-tests failure;
build success is not a passed guest/workload qualification.

1284 reads the headers package in memory, saves only its .config text and
archive indices, and retains no headers/source tree or boot binary.1285
prepares the existing co-run workload and checks its shell syntax. After
the inputs-restored marker arrived,1286 compares the same stock config
against the actual restored inputs/kernel.config. All three jobs return0,
CC/LD/AR0/0/0, guest0. No image, kernel, application or component was compiled.

## Configuration difference

stock.config and native-observed.config retain both full texts;
config-differences.csv retains every unequal recorded value. The final
Native input has1612 recorded options, the stock config11124. There are
10346 textual differences:724 where both configurations record a value,
9622 where one lacks a record. An absent record remains `absent`, never
silently converted to an explicit disabled option. These counts are
configuration observations, not performance or correctness results.

| Relevant option |Restored Native input|Ubuntu stock|
|---|---|---|
|Compiler|Clang18.1.3|GCC15.2.0|
|NR_CPUS|8|8192|
|PREEMPT_DYNAMIC|n|y|
|HZ_PERIODIC|y|n|
|HZ / PREEMPT_LAZY|1000 / y|1000 / y|
|CPU_MITIGATIONS|n|y|
|TRANSPARENT_HUGEPAGE|n|y|
|OVERLAY_FS|y|m|
|EXT4_FS / JBD2|y / y|y / y|
|VIRTIO_PCI / VIRTIO_BLK / VIRTIO_NET|y / y / y|y / y / y|
|FUNCTION_TRACER / SCHED_CLASS_EXT|n / n|y / y|
|DEBUG_INFO_DWARF4 / DWARF5|y / n|n / y|

config-highlights.csv preserves additional exact values. These differences
are part of the requested prebuilt comparison; they are not tuned away.
Boot-time selected preemption, mitigations, clock and actual release still
need capture in the guest. Build-time flags alone do not tell the runtime
state. The old will build config was byte-identical to the restored input
config, but1286 independently records the restored path and its timestamp.

## Same-rootfs guest command

commands.json contains the exact prepare and future guest commands.
prepare.py calls the existing application_cases.switch_workload without a
package and then the existing realtime.execute guest/observer function.
It implements no second workload or QEMU driver. It retains nginx/Redis/
PostgreSQL, their common runtime libraries and pg_amcheck, the same
installed-toolchain4GiB data disk and tracked libbpf source. It preserves
2048MiB,4vCPUs, host CPUs0–3,5s warmup,30s wrk/pgbench windows and one million
requests per Redis SET/GET test. Compilation here is the existing userland
libbpf workload, not a kernel/image rebuild. BPF statistics are common
diagnostics and do not establish stock publication or component coverage.

stock-plan.json lists every staged file and one missing runtime file:
inputs/stock-modules/overlay.ko. Overlay is a module in the prebuilt config;
ext4 and virtio drivers are built in. Before running, extract the matching
overlay module from the listed modules package, record its actual modinfo
dependencies and include any required dependency closure. The generated
launch loads it before the existing overlay data-disk setup and records
the result/modules. No module is compiled. This missing input is explicit,
not a successful boot claim.

The future run uses the one Native storage slot, inputs/native.bzImage,
after the existing archive procedure replaces that single active base.
It does not retain a second base beside the restored isolation image.
`native` in this command is the storage slot name; stock-plan.json labels
the actual intended stock build. The reused runner's legacy requested-rung
metadata must be read separately from stock.config, actual boot path,
uname, cmdline and this archive record. Do not label that arm eBPFOS Native.

## Limits and next step

The host task is complete: a prebuilt binary is located, actual config
differences are recorded, and the common-rootfs/workload command is ready
with its named missing module. No performance ratio or application result
exists yet. The single-base stock run follows the prioritized Native/AOT
retirement regressions, item24, case3 and item8; it does not replace their
current image while restoration is in progress. A result would compare
two configured systems, not isolate a verifier/compiler cost. The paper,
benchmark settings and frozen kernels are unchanged.

## Must-item continuation on will

[modules-1390/analysis.md](modules-1390/analysis.md) supplies the actual
prebuilt overlay payload,519169B,zero declared dependencies,matching recorded
vermagic;1390 returns0 and image CC/LD/AR0/0/0. The previous co-run plan is
historical preparation; commands.json table_commands now reuse the exact
original per-application/compilation measurements in single-image mode.
Four actual CLI/shell dry-runs return0;1392 focused host test passes. A stock
boot and whole cohort are pending the single-slot transition between current
runs and the coordinator's external-archive restoration path. Direct will
SSH remains unavailable; no second base or replacement workload is created.

## Completed stock table and restored Native slot

Job1395 returns0 with all40 arms (ten each nginx,PostgreSQL,Redis,libbpf).
Results-1395 retains full outputs, descriptions, host load/wait streams,
readers1401–1404, configuration limits and the actual restoration marker.
Medians are nginx43550.24requests/s,p993.835ms;PostgreSQL3469.4805175TPS,
p9922.4435ms;Redis GET37343.395/SET31577.1requests/s;libbpf6.2060187345s.
AOT1331 overlaps the first part; this is not quiet-host timing or an isolated
cost ratio. All40 actual releases are stock7.1.8-070108-generic. The existing
coordinator service restores c642 by16:42,verified by cmp. Image CC/LD/AR
remain0/0/0; the ten userland builds are the compilation workload only.
