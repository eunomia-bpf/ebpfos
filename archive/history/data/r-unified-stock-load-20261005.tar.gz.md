# r-unified-stock-load-20261005.tar.gz

Recorded 2026-10-10 from `results/r-unified-stock-load-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 307,200 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/UNIFIED.md](../../../docs/history/runtime-before-end-state/UNIFIED.md):

> The complete standalone guest admitted **6/784**, matching M2's earlier
> same-object run. First failures are **711 BTF resolutions / 67 verifier
> rejections**. Resolution splits into 549 absent function imports, 158 absent
> variable imports and four prototype mismatches. The largest verifier cluster
> is 42 accesses beyond typed container bounds. All original diagnostics remain
> in `results/r-unified-stock-load-20261005/first-successful-load.log`; its full
> paired table is `stock-loads.tsv`, clusters are `verified-load-summary.json`.
> The pinned guest reports the typed lease absent. The native BusyBox control
> outputs match; **zero functions were bound or ran compiled**, with zero
> bound-route calls/fallbacks. This is not a composed-output proof or a count
> of all ordinary native calls.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `r-unified-stock-load-20261005/guest.log`: PROGRAM ebpfos_program FAIL fd=-2
- `r-unified-stock-load-20261005/guest.log`: libbpf: prog 'ebpfos_program': BPF program load failed: -EACCES
- `r-unified-stock-load-20261005/guest.log`: LOAD_RESULT -22
- `r-unified-stock-load-20261005/build.tsv`: counts.reason.error: kernel-src/fs/exec.c:1060:3: in function unshare_sighand void (ptr, ptr): A call to built-in function 'memcpy' is not supported.=1
- `r-unified-stock-load-20261005/build.tsv`: counts.reason.error: kernel-src/mm/mmap.c:1230:8: in function vm_brk_flags void (i64, i64, i1, ptr): 0x5978d167c970: i64 = GlobalAddress<ptr @do_vmi_munmap> 0, kernel-src/mm/mmap.c:1230:8 too many arguments=1
- `r-unified-stock-load-20261005/build.tsv`: counts.reason.error: <unknown>:0:0: in function ebpfos_function_entry ptr (ptr, ptr, ptr, i64, i64, ptr): stack arguments are not supported=1

The extract contains 6,899 observation/field/table rows from 7 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 16 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-unified-stock-load-20261005.tar.gz.001.csv](r-unified-stock-load-20261005.tar.gz.001.csv).
