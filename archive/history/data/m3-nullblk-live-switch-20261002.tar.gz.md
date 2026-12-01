# m3-nullblk-live-switch-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-nullblk-live-switch-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M3; stored allocation 10,924,032 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/null_blk/STATUS.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/null_blk/STATUS.md):

> - **KVM takeover pass:** `results/m3-nullblk-native-20261001T121028Z/guest.log` (4 vCPU, Linux 7.1.8-00156-gdffaffb6e134-dirty, Clang 18.1.3, `memory_backed=0`, `irqmode=0`). The same held `/dev/nullb0` FD completed direct 4 KiB writes and reads in every phase while BusyBox dd transferred 1 MiB in each direction. The generic `blk_mq_ops.queue_rq` route recorded 11 native entries, then one missing-provider fault and 22 native entries, then the unchanged-source provider passed the stock verifier, admission and publication. Its component epoch completed 11 requests with **zero new native route entries**. Direct I/O and dd passed again after return to native and detach. The dirty suffix reflects concurrent uncommitted L1 service edits in the shared checkout; this provider uses no new effect. This proves request completion for the configured no-storage workload, not data persistence or other null_blk modes.
> - The provider is generated from unchanged `drivers/block/null_blk/main.c`, specifically `null_process_cmd`, through the BPF arch port and LLVM. With `memory_backed=0` and `badblocks.shift=-1`, LLVM specializes that source path to success; the admitted provider has 15 BPF instructions and no foreign relocations (`results/m3-nullblk-native-20261001T120813Z/source-provider/`). The generic L1 route performs terminal request start/end. No arena is used, and no verifier rule or budget changed.
> - The BTF generator resolves `blk_mq_ops.queue_rq` and reproduces the route header (`results/m3-nullblk-20261001/mqops-generated.h`). The route is per request queue, routes driver batches through `queue_rq`, and leaves other operations native. The no-storage result does not cover polling, timers, injected faults, badblocks or memory-backed I/O.
> - **Incremental cost:** 0 new L1 effects; 0 new arch headers; 6 generic source-driver module-identity lines; 297 generic kernel route/UAPI/generated-header lines; 65 BTF generator lines; 126 source adapter/build/package lines; 303 direct-I/O and dd oracle/KVM harness lines.
> - **Next:** the requested no-storage completion outcome is reached. Extending to memory-backed modes requires storage-state ownership and page effects; ramfs remains recorded as blocked on the shared page cache.
> - **Concurrent KVM pass:** two threads on one held direct-I/O FD completed 64 operations per phase through native, absent-provider fallback, source component, return to native, and detached paths. Clean kernel `da9178954`; stock verifier passed; component epoch had 75 requests and zero new native entries. Raw: `results/m3-nullblk-concurrent-20261002/`; summary: `concurrent-summary.md`. Cost: 0 effects, 0 arch headers, 0 driver code. The generic `queue_rq` package and memory-backed ownership remain open.
> - **Live-switch KVM pass:** one direct-I/O worker spanned native→component→native queue switches; 96 read/write pairs completed, with 64 component requests and zero native entries during the component interval, then 64 native requests after return. Clean kernel `da9178954`; raw: `results/m3-nullblk-live-switch-20261002/generated-final/`; summary: `live-switch-summary.md`. No new effects, arch headers, or driver code. This does not prove an in-flight request at the exact quiesce instant. Next: generic `queue_rq` pointer adapter or memory-backed state ownership.
> - **Post-entry fault safety:** clean kernel `0c56cb5d2` passed real KVM error-path oracles for both `queue_rq` (null_blk) and `submit_bio` (brd): entered diagnostic providers returned `EIO`, with one fault and zero native replays; brd data stayed unchanged. Missing-binding fallback and unchanged-source null_blk takeover still passed. Raw: `results/m3-block-postentry-20261002/*-kvm-clean/`; summary: `postentry-fault-summary.md`. Cost: 0 effects, 0 arch headers, 0 per-driver production code. Next: generic pointer/state adapter for a complete block callback package.

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/null_blk/live-switch-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/null_blk/live-switch-summary.md):

> Raw guest output: `results/m3-nullblk-live-switch-20261002/generated-final/`.
> This proves progress while a workload spans both switches; it does not prove
> that a request was inside the gate at the precise quiesce instant. The package
> is the source-derived `null_process_cmd` fixture, not a generated full
> `queue_rq` callback package. It covers the no-storage mode only, with no
> arena. Incremental cost: zero effects, zero arch headers, zero driver code;
> only the oracle and runner changed.

Recorded command/input/tool observations:

- `m3-nullblk-live-switch-20261002/generated/guest.log`: [    0.000000] Linux version 7.1.8-00226-gda9178954994 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #73 SMP PREEMPT_DYNAMIC Fri Oct  2 05:30:30 UTC 2026
- `m3-nullblk-live-switch-20261002/generated/command.txt`: image=/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage
- `m3-nullblk-live-switch-20261002/generated/command.txt`: build=/workspaces/repository/.build/kernel-x86_64
- `m3-nullblk-live-switch-20261002/generated-final/guest.log`: [    0.000000] Linux version 7.1.8-00226-gda9178954994 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #73 SMP PREEMPT_DYNAMIC Fri Oct  2 05:30:30 UTC 2026
- `m3-nullblk-live-switch-20261002/generated-final/command.txt`: image=/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage
- `m3-nullblk-live-switch-20261002/generated-final/command.txt`: build=/workspaces/repository/.build/kernel-x86_64

Observed results (source statements, including failed attempts):

- `m3-nullblk-live-switch-20261002/generated/qemu-exit-code.txt`: 1
- `m3-nullblk-live-switch-20261002/generated/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-nullblk-live-switch-20261002/generated/guest.log`: [    0.556291] Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-nullblk-live-switch-20261002/generated/guest.log`: M3_NULL_CONCURRENT phase=native threads=2 operations=64 pass=1
- `m3-nullblk-live-switch-20261002/generated/guest.log`: M3_NULL_DD_PASS phase=native bytes=1048576_each_direction
- `m3-nullblk-live-switch-20261002/generated/guest.log`: M3_NULL_CONCURRENT phase=fault_fallback threads=2 operations=64 pass=1
- `m3-nullblk-live-switch-20261002/generated-final/guest.log`: M3_NULL_DD_PASS phase=return_native bytes=1048576_each_direction
- `m3-nullblk-live-switch-20261002/generated-final/guest.log`: M3_NULL_LIVE_SWITCH pairs=96 component_added=64 native_added=64 pass=1
- `m3-nullblk-live-switch-20261002/generated-final/guest.log`: M3_NULL_CONCURRENT phase=detached threads=2 operations=64 pass=1
- `m3-nullblk-live-switch-20261002/generated-final/guest.log`: M3_NULL_DD_PASS phase=detac[    3.885653] m3-null-oracle (91) used greatest stack depth: 13128 bytes left
- `m3-nullblk-live-switch-20261002/generated-final/guest.log`: M3_NULL_ROUTE_NATIVE_PASS
- `m3-nullblk-live-switch-20261002/generated-final/guest.log`: M3_NULL_NATIVE_PASS

The extract contains 119 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 26 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [m3-nullblk-live-switch-20261002.tar.gz.key-001.csv](m3-nullblk-live-switch-20261002.tar.gz.key-001.csv).
