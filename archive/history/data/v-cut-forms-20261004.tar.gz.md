# v-cut-forms-20261004.tar.gz

Recorded 2026-10-10 from `results/v-cut-forms-20261004.tar.gz`. Run date 2026-10-04 (name); workstream V; stored allocation 3,444,736 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> For the remaining helper-ended terminal forms, a focused generic native-cut
> and standard LLVM entry-inlining/O2 retry compiled `prepare_creds` into a
> well-formed program with terminal exits/jumps. Its source and generated
> entry IR retain returns. The real KVM load admitted **0/1**, ending at
> `calling kernel function kmem_cache_alloc_noprof is not allowed` (c/U).
> The retry imports the allocator whereas the older selected closure retained
> allocator source, so this comparison does not isolate a terminator-lowering
> rule. No retry was selected. The object, IR excerpts, disassembly, coverage,
> and completed guest log are in
> `results/v-cut-forms-20261004/terminal-debug/`. No exit was appended and no
> substitute result or runtime-check fallback was introduced.

Recorded command/input/tool observations:

- `v-cut-forms-20261004/terminal-debug/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `v-cut-forms-20261004/r11-pinned221/compile/coverage.tsv`: counts.first_failure.=13
- `v-cut-forms-20261004/r11-pinned221/compile/coverage.tsv`: counts.first_failure.unmapped_inline_asm=1
- `v-cut-forms-20261004/r11-pinned221/compile/coverage.tsv`: rows=14
- `v-cut-forms-20261004/terminal-debug/native-btf-functions.txt`: trace_raw_output_percpu_alloc_percpu_fail
- `v-cut-forms-20261004/terminal-debug/native-btf-functions.txt`: tracefs_failed_creating
- `v-cut-forms-20261004/terminal-debug/native-btf-functions.txt`: tty_ldisc_failto

The extract contains 13,287 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 96 regular files and read 60 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [v-cut-forms-20261004.tar.gz.001.csv](v-cut-forms-20261004.tar.gz.001.csv), [v-cut-forms-20261004.tar.gz.002.csv](v-cut-forms-20261004.tar.gz.002.csv).
