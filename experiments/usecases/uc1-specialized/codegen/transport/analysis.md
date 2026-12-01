# Result transport during the frame-cohort export

## Question

Can the existing guest launcher export results from the retained frame kernels without `/proc/self/pagemap`, preserving the real workload and JIT-export outputs? Does this remove the common cohort's preparation delay?

## Setup and mechanism

The retained before/after native producer kernels lack pagemap. The existing physical-memory exporter reports `RAM export open: No such file or directory` and falls back to UART. The first common BPF batch completes on the before kernel. Its exported archive is 4,264,591 bytes.

Commit ed58eef9d7 extends the existing `tools/kvm_guest/memory.py` transport. The launcher supplies a temporary named virtio port; the existing RAM-export failure path discovers it and sends the archive through that port. The existing console acknowledgement keeps the guest alive until the announced bytes arrive. Kernels with neither usable pagemap nor the named port retain UART fallback. The change adds no compiler, verifier or kernel execution-path rule, and imports nothing from `verifier/`. It changes result transport after the workload, without changing the Linux bodies, BPF inputs, driver, native object, or workload commands.

The bulk control uses the same completed first-batch files, pools, before kernel and export driver, four vCPUs and 4096 MiB. The fresh repeat explicitly uses an initially empty experiment cache. Its earlier repeat hit the shared verdict cache and is recorded separately as a host collection, not a new KVM measurement. Native before/after controls use the retained workload-control configuration, two 2048-MiB guests and all seven existing process/file workloads plus the existing virtio-console byte stream.

The launcher reads fresh transport code between guests. While the full controller was running, I edited that code before committing it; fresh launches could consume the draft. I paused my controller and preserved the attempts, then committed and pushed before the positive native controls and fresh bulk repeat. The full controller was terminated after its existing exporter reported the unrelated capture-symbol setup failures below. No other workstream's process was stopped.

## Results

| Control | Result |
|---|---|
| Native before and after | All seven workload outputs and existing console bytes match |
| Native-before result transport | 7,233 bytes in 0.013452 s; launcher return 0 |
| Native-after result transport | 7,260 bytes in 0.006964 s; launcher return 0 |
| Fresh bulk result transport | 4,271,569 bytes in 0.033376 s; normal export and collection return 0 |
| Bulk guest stage, before / after | 539.122 / 539.769 s; ratio 1.00120, **no observed improvement** |
| Bulk collection, before / after | 20.171 / 13.834 s |
| Bulk combined guest stage and collection | 559.293 / 553.603 s; one-run ratio 0.98983, insufficient for a speedup claim |
| Cached repeat | No new guest; its 128.429-s guest-stage field is host cache/materialization work |

The fresh bulk supervisor spends 446.477 s before its completion receipt, while the stream transfer itself takes 0.033376 s. That interval includes boot, input extraction, loads/JIT and archive preparation; this control does not separate those costs. The higher-level guest-stage field also includes host preparation and cache work. Fast transfer therefore does not establish that UART caused the dominant end-to-end delay.

At the observed first-batch rate, two full export arms would take roughly three hours if the other batches cost the same, before image links and the fifteen native/before/after timing boots. Batch complexity and shared-host load make this a planning estimate. The shortest continuation that preserves the planned fair comparison is to repair the native producer using its existing boot-capture transform, reuse this completed BPF cohort, and perform cached native relinks; another whole source compile is not yet justified by these failures.

## Setup failures and pending frame comparison

The full before export reaches unresolved `__ebpfos_captured_runtime_ptr___dentry_cache` in `dcache_init`, then unresolved `__ebpfos_captured_runtime_ptr_USER_PTR_MAX` in `arch_cpu_finalize_init`. These are failed loads before a usable JIT verdict, not native fallback and not new verified admission. Their raw stderr and driver return 1 are retained. A subsequently running batch was interrupted when stopping that failed setup; it is not a performance result.

The actual normal native producer plugin lacks the boot-capture transformation present in the source preparation path. An existing uncommitted edit to `tools/aot/function_sections.cpp` adds the existing `runtime_capture::lowerInitializers(..., true)` transform at final LTO. It was left intact and was not built or committed as part of this transport step. The common emitted objects are retained in the prepared archive named in config.json; compressed ABI inputs also remain available. Expanded provider IR was retired only after its consumers ended.

The five paired AOT frame boots, stock/support-native/AOT E1, and whole-private-chain E2 remain pending. This transport result does not identify the largest runtime cost of AOT bodies and does not demonstrate a per-process kernel gain against stock. The earlier profile attribution remains limited to generic frame, addressing and memory-lowering costs without ranking which is largest. Closed failed-before ABI controls remain closed setup failures.

## Limits and conclusion

This is one bulk before/after setup observation on a loaded shared host, not medians or a quiet-window performance experiment. Cache conditions, scheduling and host preparation differ. The old serial supervisor receipt is empty, so its transfer-only duration is unavailable. The archives include changing diagnostics and timing data and are not claimed byte-identical. The existing output oracles and successful normal collection supply the functional evidence.

The generic port fallback works for both retained native kernels and a fresh real bulk export. It preserves the pre-existing console stream. **Bulk end-to-end preparation has no demonstrated gain.** The source/native boot-capture mismatch must be repaired before the frame images and fair stock comparisons can proceed; no function is omitted or relabelled to bypass it.
