# r-dead-entry-prune-20261003.tar.gz

Recorded 2026-10-10 from `results/r-dead-entry-prune-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 2,469,888 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/dead-entry-btf-retry-metric.md](../../../docs/history/runtime-before-end-state/dead-entry-btf-retry-metric.md):

> Image: `.build/s-busybox-counter-fields/bzImage`, SHA-256
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
> Compiler: Ubuntu clang/LLVM 18.1.3. Raw paired coverage, compiler diagnostics,
> and 4-vCPU KVM guest output:
> `results/r-dead-entry-prune-20261003/`. The count is stock verifier
> admission for synthetic checked entries, not live BusyBox substitution.

Recorded command/input/tool observations:

- `r-dead-entry-prune-20261003/merged/guests/0.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `r-dead-entry-prune-20261003/merged/guests/1.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `r-dead-entry-prune-20261003/merged/guests/2.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `r-dead-entry-prune-20261003/merged/guests/0.log.gz`: libbpf: failed to find BTF for extern 'phys_base': -2
- `r-dead-entry-prune-20261003/merged/guests/0.log.gz`: OPEN_FAIL -2
- `r-dead-entry-prune-20261003/merged/guests/0.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-dead-entry-prune-20261003/merged/guests/0.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-dead-entry-prune-20261003/control/coverage.tsv`: numeric.indirect_calls.count=993
- `r-dead-entry-prune-20261003.tar.gz:artifact-counts`: regular_files=27
- `r-dead-entry-prune-20261003.tar.gz:artifact-counts`: member_bytes=3425574

The extract contains 61,972 observation/field/table rows from 8 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 27 regular files and read 17 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-dead-entry-prune-20261003.tar.gz.001.csv](r-dead-entry-prune-20261003.tar.gz.001.csv), [r-dead-entry-prune-20261003.tar.gz.002.csv](r-dead-entry-prune-20261003.tar.gz.002.csv), [r-dead-entry-prune-20261003.tar.gz.003.csv](r-dead-entry-prune-20261003.tar.gz.003.csv), [r-dead-entry-prune-20261003.tar.gz.004.csv](r-dead-entry-prune-20261003.tar.gz.004.csv), [r-dead-entry-prune-20261003.tar.gz.005.csv](r-dead-entry-prune-20261003.tar.gz.005.csv), [r-dead-entry-prune-20261003.tar.gz.006.csv](r-dead-entry-prune-20261003.tar.gz.006.csv), [r-dead-entry-prune-20261003.tar.gz.007.csv](r-dead-entry-prune-20261003.tar.gz.007.csv).
