# PoC8: matched ordinary-call cost, publication pause and usefulness

One already-executing ordinary memory predicate supplies a bounded [PoC8](../../../../docs/poc-review-2026-10-17.md#gaps-and-the-next-experiments) measurement: native, unchanged compiled and proposed compiled versions, three resident compiled pairs, one `clock_gettime(CLOCK_MONOTONIC)` reader for every primary interval. No probes are attached. A separate unmodified-entry native boot is the functional oracle. The compiled guest also interleaves native windows, which supply its within-guest matched cost reference. No bootstrap or general closure/shared-state composition claim is made; the existing whole-image census continues independently.

**Ordinary-call cost:** fresh private anonymous mappings are prefaulted with17/29/43, then their middle page becomes read-only outside timing. Timing surrounds one ordinary `mprotect(..., PROT_READ|PROT_WRITE)` syscall. The exact recorded input key is guest mapping limit,total process maps before that call,and three data-region VMAs. All three forms share 1 keys: 310 calls match and 0 remain explicitly unmatched. Pointer identities/full kernel object graphs are not claimed identical. Changed code intentionally leaves three VMAs while original code merges to one; bytes and syscall results agree.

| Form | Total maps before | Matched samples | Median ns | p95 ns |
|---|---:|---:|---:|---:|
| native | 17 | 124 | 1660.0 | 2270 |
| unchanged-compiled | 17 | 93 | 1710 | 2260 |
| changed-compiled | 17 | 93 | 1140 | 2100 |

These are whole syscall costs including the native caller,locks,clock brackets and kernel work,not isolated predicate/binding prices. Input enumeration before timing warms mapping metadata;this is not a cold-call benchmark. [Exact matched rows](matched-calls.csv), [copy variation](copy-costs.csv), [all samples](samples.csv). Both compiled forms carry the same TGID routing mechanism;PID1 takes unchanged or proposed code as specified. The native reference includes no router. No cross-run span median or assumed per-call selector price is subtracted.

**Switching pause:** synchronous publication-request wall time for the selected serial test caller,measured separately from work:

| Operation | Samples | Median ns | Maximum ns |
|---|---:|---:|---:|
| cold-link | 3 | 1361076 | 1855944 |
| hot-switch | 3 | 1754413 | 2057299 |
| restore-native | 3 | 163589490 | 224286957 |

This includes map transport,kernel drain/patch work and scheduler/host delays. Native restoration is the largest observed pause;its maximum224.3ms and the changed fresh-call maximum28.4µs remain visible,without assigning either tail to a compiler cause. It is not a whole-machine stop interval or a bound for concurrent applications. [Every request](requests.csv), [pause distributions](switch-pause.csv). Cold preparation/open/load is separate and not hidden inside ordinary calls. Actual entry bytes match all 9 switch/restoration observations.

**Workload usefulness:** identical20,000 protection-pair requests per steady window,with fresh matching one-VMA data regions at the start. Subsequent VMA work intentionally diverges. Setup and teardown remain separate;their measured sum with the loop excludes input-reading/check/report overhead:

| Form | Metric | Windows | Median ns |
|---|---|---:|---:|
| native | workload_ns | 12 | 48638219.0 |
| native | setup_ns | 12 | 10100.0 |
| native | teardown_ns | 12 | 5630.0 |
| native | measured_lifecycle_ns | 12 | 48654714.0 |
| unchanged-compiled | workload_ns | 9 | 51100139 |
| unchanged-compiled | setup_ns | 9 | 12550 |
| unchanged-compiled | teardown_ns | 9 | 6800 |
| unchanged-compiled | measured_lifecycle_ns | 9 | 51246631 |
| changed-compiled | workload_ns | 9 | 17987904 |
| changed-compiled | setup_ns | 9 | 7341 |
| changed-compiled | teardown_ns | 9 | 5350 |
| changed-compiled | measured_lifecycle_ns | 9 | 17998195 |

[All costs including native-oracle controls](workload-costs.csv). In the native arm,all form labels replay native code;actual_version remains0. A faster loop alone is not a lifecycle or general application improvement;the extra two VMAs and the earlier pressure-triggered rollback remain real costs. Within-guest form order reverses for the middle copy;copies and every sample remain visible. No confidence interval or universal near-native claim follows from these small samples.

Both KVM boots pass 4798 checks,620 fresh calls and 1,200,000 steady pairs;all arenas release and all 2040 post-window sentinel comparisons pass. The same prepared source-derived original/proposal objects from the agent loop are normally verified before linking;all six stay resident until teardown. Both graphs contain real compiled bodies. No placeholder,verifier/JIT/kernel change,new KOperation or budget change is used. [Loads](loads.csv), [JIT exports](exports.csv), [checks](checks.csv). This extends one no-hook demonstration and adds zero whole-image replacement names.

Raw:`results/wk-matched-20261017T083829Z/`; declared plan,exact prepared source/tools/derived inputs,host build logs and actual QEMU/serial/export/verifier/JIT/journal evidence. Borrowed9fee8d4a292c image,Linux7.1.8#6,four CPUs/2GiB,actual TSC before/after;unchanged million-instruction budget and inherited2048-versus-upstream256 subprogram cap. No canonical IR/BTF/image copy. Reproduce extracts with`report.py --raw results/wk-matched-20261017T083829Z --out OUT`;restore prepared inputs in owned scratch and use`run.py --state STATE --label NEW_LABEL` with or without`--native`. Coverage refreshes remain twice daily.

After result/CSV push,56 archived members were compared before retiring `.build/wk-whole-kernel/wk-matched-20261017T083829Z`:62 files/44879872 allocated bytes. [Retirement](retirement.csv). Extracts reproduce after deletion;allocated file bytes are not exclusive reclamation.
