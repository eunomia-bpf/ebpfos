# m2-unified-typed-load-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-unified-typed-load-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 344,064 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The full typed-export KVM stock-load checkpoint (`46662a6d`) finds **0/82**
> deleted paths present; raw
> `results/m2-unified-typed-load-20261005/{python-start,python-final,report/python}/`.
> Python selects the completed compiler objects, copies rootfs inputs, launches
> KVM, decodes console gzip and joins actual stock verdicts. New reporting
> regexes inspect libbpf/verifier diagnostics only; no source, IR or ELF is
> produced or rewritten. The unchanged C loader calls stock libbpf, not a
> removed generator. The temporary console-frame recovery is recorded with
> its original wire log and gzip CRC checks; no verdict is invented.

Recorded command/input/tool observations:

- `m2-unified-typed-load-20261005/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-unified-typed-load-20261005/guest.log`: PROGRAM ebpfos_program FAIL fd=-2
- `m2-unified-typed-load-20261005/guest.log`: libbpf: prog 'ebpfos_program': BPF program load failed: -EACCES
- `m2-unified-typed-load-20261005/qemu-exit-code.txt`: 0
- `m2-unified-typed-load-20261005/guest.log`: LOAD_RESULT -22
- `m2-unified-typed-load-20261005/build.tsv`: counts.reason.error: kernel-src/mm/mmap.c:1230:8: in function vm_brk_flags void (i64, i64, i1, ptr): 0x5978d167c970: i64 = GlobalAddress<ptr @do_vmi_munmap> 0, kernel-src/mm/mmap.c:1230:8 too many arguments=1
- `m2-unified-typed-load-20261005/build.tsv`: counts.reason.error: <unknown>:0:0: in function ebpfos_function_entry ptr (ptr, ptr, ptr, i64, i64, ptr): stack arguments are not supported=1
- `m2-unified-typed-load-20261005/python-start/restored.tsv`: rows=0

The extract contains 22,128 observation/field/table rows from 22 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 33 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-unified-typed-load-20261005.tar.gz.001.csv](m2-unified-typed-load-20261005.tar.gz.001.csv), [m2-unified-typed-load-20261005.tar.gz.002.csv](m2-unified-typed-load-20261005.tar.gz.002.csv), [m2-unified-typed-load-20261005.tar.gz.003.csv](m2-unified-typed-load-20261005.tar.gz.003.csv).
