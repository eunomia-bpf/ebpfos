# Completed-record compression reduced stock-guest transport time

Large completed verifier logs can dominate a stock guest's serial transfer even when compilation and checking have finished. Reducing that transfer cost must preserve every verdict/log byte and remain separate from measuring verifier or whole-image rerun speed.

## What happened

The [October 30 minimal measurement input](../../experiments/measure/ladder/analysis.md)
omits `CONFIG_PROC_PAGE_MONITOR`, so its guest has no `/proc/self/pagemap` for
the shared RAM exporter. The first control records `RAM export open: No such
file or directory` and returns no result archive. The existing serial channel
then returns complete BusyBox and virtio outputs matching native. The
measurement recipe selects that channel for its boot child without changing
the parent environment or adding kernel features. Both attempts remain in
the [workstream CSV](../../experiments/measure/ladder/runs.csv); this is result
transport evidence, with no compiled-body or coverage claim.

The IMAGE startup control repeats that missing-pagemap failure. The shared
launcher now sends the original archive through its existing serial framing
when RAM preparation or its helper fails. This also covers retained scripts
using shell `-e` and either legacy framing format. Serial formatting has one
implementation. The ordinary completion marker retires the guest after either
transport finishes. Focused host controls and default-launcher native/AOT KVM
comparisons pass on the minimal image; a pagemap-enabled guest still returns
the exact binary payload through QEMU memory. The [startup PoC and CSV](../../experiments/aot/a3d/rung1/startup-source/analysis.md)
retain both paths and the earlier failure. No kernel feature is added for
result export, and the full configured-source rung remains open.

WK's changed-rule replay spent 691 seconds in stock load batches while compressed saturated logs travelled over the canonical guest's serial console. A prior [UART clock control](uart-clock-transport-control.md) slowed the measured path, so a new control changed compression after loading rather than the image or clock.

On 2026-10-10 [152548ca](https://github.com/eunomia-bpf/ebpfos/commit/152548ca8d054900d17334d55275917d8c0e8692), one stock KVM guest transferred two real saved loader triplets six times, alternating BusyBox gzip and checksummed zstd level 1. The same complete 16,783,360-byte tar became 329,834 versus 154,694 bytes. Transfers took 14.828–14.872 versus 6.761–6.983 seconds; every recovered tar and all six members were byte-identical. This guest performed zero BPF loads or entries. A separate ordinary WK KVM guest admitted the actual named `to_ratio` body through the new transport, with its eight original instructions intact; its entry was never executed. [Analysis and adjacent CSV](../history/wk-runs/wk-20261010T110731Z-result-compression.md) cite `results/wk-20261010T110731Z/result-compression/`, executed scripts and compressed serials.

Both use canonical stock Linux 7.1.8 #10 in place, default UART clock, four vCPUs and 4 GiB. The ordinary-harness check loads the unchanged prepared ELF and retains a closed source leaf, but supplies no new whole-image headline. Independent readback recovers all six tars/members and re-derives that verdict with zero new compiler/KVM calls. Its [first field-name failure](wk-audit-used-nonexistent-admission-field.md) is separate from the load. After analysis/extract publication, [3ea2668e](https://github.com/eunomia-bpf/ebpfos/commit/3ea2668e804abaadd1110b4fb47ec3ee6fd9b645) retires 13 private generated files totaling 34,761,741 bytes, retaining measured codec/scripts/serials/loader records and leaving active WK/canonical inputs untouched.

The October 14 [selective keyboard-cut prototype](../experiments/proto/archive/loops/keyboard-selective-loop-cut/analysis.md) repeats the output-volume problem: `results/proto-keyboard-select-20261014-01/` completes native execution, but its compiled archive exceeds a 240-second serial window; the verbose uncut verifier log alone is 67,108,863 bytes. Partial recovery retains the controller verdict and named step logs, not the complete case/record stream. The `-02/` pair requests failure/statistics logging for the uncut refusal and allows 600 seconds for transport. It matches 10,752 native/BPF comparisons and all 65,232 common saved-record pairs, with native/BPF executable sections unchanged across attempts. This is a diagnostic-output setting, not a verifier-budget change, speed measurement or claim that the earlier stream completed.

## Root cause

The stronger measured compression reduced bytes sent over the same transport; this is an inference supported by smaller payloads and shorter transfers. The fixed-order, single-guest comparison does not isolate shared-host scheduling or establish a whole-rerun speedup. Selected saturated logs compress differently from arbitrary outputs. The previous 35.10-minute single-plugin rerun still exceeds the minutes target; its replacement timing is pending.

## Options and trade-offs

A small static helper encodes completed records after loader children finish. Host decoding checks the zstd frame and streams gzip output, retaining the original tar members and existing report readers. This trades one derived helper and host transcoding for fewer serial bytes; memory is bounded inside the helper. Frozen snapshots without it retain gzip. Checksummed decoding preserves the existing protection against observed incomplete/corrupt console archives; nine corruption controls refuse damaged streams. Host controls are diagnostics; the distinct real KVM integration supplies the execution evidence.

Keeping gzip avoids another helper and retains older frozen snapshots, with the observed larger payloads. Changing UART/image features would alter another part of the comparison and the prior clock control did not help. The C++ codec plus Python orchestration costs build/transport work rather than new compiler semantics, preserves Linux and stock admission, and fits [Design P4/P9](../../docs/design.md). Checks protect the actual observed serial-corruption problem; no new signature/provenance gate is added. Saturated selected logs need not predict typical compression or complete-rerun latency.

## Decision and rule location

The [C++ codec](../../tools/componentizer/whole_kernel/result_codec.cpp), [runner](../../tools/eval/whole_image/run.py) and [host controls](../../tools/eval/whole_image/test_result_codec.py) own completed-record transport. The active run remains frozen; the next ordinary snapshot adopts the helper, whose production build matches the measured bytes. [Design P9](../../docs/design.md) owns feedback latency; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution claims and evidence retention. This codec changes neither compiler IR, BPF bodies nor verifier semantics/limits.

## Notice it early

Measure time and byte volume through loading, transfer, decode and audit separately. Compare complete decoded records as well as elapsed transfer, then measure the complete changed-rule rerun. Retain failures and outliers; do not rename a transport integration load as entry execution or a full-run gain.

## Related lessons

[UART clock control](uart-clock-transport-control.md), [serial interleaving](interleaved-serial-records.md), [saved-load audit fields](wk-audit-used-nonexistent-admission-field.md), [unchanged-unit cache identity](context-metadata-kind-cache-invalidation.md).


## Compressed serial output still dominates a scoped cycle,October17

The [234507 transport control/CSVs](../history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/transport-control.md) finds the real scheduler guest already streaming compressed WK_RESULTS output after preparation,buttens ofMB still cross the emulated UART via per-byte host writes. The unchanged image has no block/network/virtio-console support,so those routes cannot be assumed. A single4CPU/4GiB control retains byte-exact262144-byte console andbinary second-UART/ringbuf output,with9.442/6.286-second marker intervals. Backend andencoded volume both change;this is not an isolated speedup orcompleted whole-cycle result. QMP drain timestamps can precede the console begin orfollow its end;future adoption needs exact binary length andcodec completion rather than treating the serial marker as a drain acknowledgement. The production route is unchanged at this checkpoint;no verifier orbudget alteration is involved.


The same [October17 follow-up/CSVs](../history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/codec-upgrade.md) compares the exact completed524490240-byte tar rather than a synthetic speed claim. Level1 produces33.22MB;level6 plus long-distance matching over128MiB produces8.63MB,with every decoded byte equal. Final C++source emits the same verified frame. One unchanged4CPU/4GiB KVM boot transfers six saved members through the final helper;the old decoder recovers all bytes. The match window is compressor workspace after loading,not a raised verifier instruction/state budget. A smaller raw frame can reduce the observed UART burden,butdoes not by itself establish shorter complete-cycle orper-call time. The ring-buffer control remains a separate unactivated route;production adoption keeps serial framing andarchives old/new helper identities.

The [October26 RT scheduler step/CSVs](../archive/experiments/rt-linking/scheduler-assembly-20261026/analysis.md) finds the same image-feature assumption in a new RAM exporter. A shared launcher appends a helper that opens `/proc/self/pagemap`; the retained RT image has `CONFIG_PROC_PAGE_MONITOR` disabled. The command session completes, but its separate native boot reports `RAM export open: No such file or directory` and then an init-exit panic. That boot supplies no differential result. A native-only retry with explicit `KVM_EXPORT_TRANSPORT=serial` keeps the image and workload, records the absent pagemap interface, and recovers the complete matching native output. The failed serial and transformed initramfs remain retained. The [lifecycle continuation/CSVs](../archive/experiments/rt-linking/scheduler-lifecycle-20261026/analysis.md) repeats the omitted setting in native control `results/rt-scheduler-lifecycle-20261026-03/`: the helper reports the same missing interface and no complete archive follows. Serial retry `-04/` uses the same image and workload binary and passes all twelve native rows, 192 yields and CPU-3 offline/online. Result export requirements must fit the actual guest configuration; a transport retry does not change verifier settings or turn the failed boot into a successful one.

The [four-method scheduler continuation/CSVs](../archive/experiments/rt-linking/scheduler-callees-20261026/analysis.md) retains a second transport failure: the full source registry makes the 600-second watchdog expire during serial export, after 3,586,469 bytes and before the archive end marker. A partial gzip prefix is diagnostic only. Both public interfaces subsequently recover complete archives with the existing watchdog set to 1,800 seconds, keeping the same image, module, workload, CPU/RAM settings, source contracts and verifier limits. All registry fields and logs remain present. Include complete result export in the diagnostic watchdog instead of truncating the source evidence or treating an incomplete stream as a successful run.

The [RT read-only class continuation/CSVs](../archive/experiments/rt-linking/function-address-20261027/analysis.md) retain another incomplete 600-second guest with a full scheduler source contract. Short console replays progress through journal preparation; a longer instrumented replay completes both generations and removal, and register sampling sees user-space allocator work. Final library/command runs complete with four GiB and a 1,800-second diagnostic watchdog, retaining all source metadata. This changes neither verifier budgets nor version code; the resource changes do not isolate a memory cause. An earlier replay omitted /run and refused before the session, and the separate native workload passes. Keep those scopes separate from the final actual execution and from performance measurements.

The [record-padding/native-control continuation/CSVs](../archive/experiments/rt-linking/record-padding-20261027/analysis.md) retain a completed guest with RAM export open reporting No such file or directory and no result archive. The scratch producer omitted the serial setting used by earlier RT runs. Keep that attempt without a workload verdict and use the existing explicit serial transport: the fresh native control and both library/command/native pairs complete on the unchanged image and resource settings. The open error does not isolate which RAM-export input was absent or establish a kernel fault.
