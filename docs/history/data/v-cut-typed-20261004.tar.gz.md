# v-cut-typed-20261004.tar.gz

Recorded 2026-10-10 from `results/v-cut-typed-20261004.tar.gz`. Run date 2026-10-04 (name); lane V; stored allocation 128,163,840 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> M2's new `alloc_pid` object first fails a denied
> `kmem_cache_alloc_noprof` native import in the raw guest case (c/U).
> `mnt_get_write_access` first fails a per-CPU pointer provenance check
> (a/V); a matching-image BTF-typed entry stopped at P's `atomic_add32`
> descriptor requirement before BPF codegen. Across the **93 current (a)**
> rows, typed entries compiled **77 and admitted 0**; their next outcomes
> are **19 (a), 27 (b), 31 (c), and 16 codegen failures**. The latter include
> `mnt_get_write_access`. The new typed compile record is in
> `results/v-cut-typed-20261004/selected890-q/`.

Recorded command/input/tool observations:

- `v-cut-typed-20261004/scalar-fentry/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 08:52:07 UTC 2026
- `v-cut-typed-20261004/scalar-fentry/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 08:52:07 UTC 2026
- `v-cut-typed-20261004/scalar-fentry/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 08:52:07 UTC 2026

Observed results (source statements, including failed attempts):

- `v-cut-typed-20261004/merged890-222/typed-coverage.tsv`: counts.first_failure.unmapped_inline_asm=16
- `v-cut-typed-20261004/merged890-222/typed-coverage.tsv`: counts.first_failure.verifier_pointer_type=60
- `v-cut-typed-20261004/merged890-222/typed-coverage.tsv`: rows=96
- `v-cut-typed-20261004.tar.gz:artifact-counts`: member_bytes=467081405
- `v-cut-typed-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=75
- `v-cut-typed-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=351

The extract contains 88,663 observation/field/table rows from 89 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,655 regular files and read 4,021 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-cut-typed-20261004/pinned221/check_globals.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-cut-typed-20261004/input/features/feature-bits.tsv: 768 rows disagree with the table header
- v-cut-typed-20261004/input/features/feature-bits.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-cut-typed-20261004/u-latest/features/feature-bits.tsv: 768 rows disagree with the table header
- v-cut-typed-20261004/u-latest/features/feature-bits.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-cut-typed-20261004.tar.gz.001.csv](v-cut-typed-20261004.tar.gz.001.csv), [v-cut-typed-20261004.tar.gz.002.csv](v-cut-typed-20261004.tar.gz.002.csv), [v-cut-typed-20261004.tar.gz.003.csv](v-cut-typed-20261004.tar.gz.003.csv), [v-cut-typed-20261004.tar.gz.004.csv](v-cut-typed-20261004.tar.gz.004.csv), [v-cut-typed-20261004.tar.gz.005.csv](v-cut-typed-20261004.tar.gz.005.csv), [v-cut-typed-20261004.tar.gz.006.csv](v-cut-typed-20261004.tar.gz.006.csv), [v-cut-typed-20261004.tar.gz.007.csv](v-cut-typed-20261004.tar.gz.007.csv), [v-cut-typed-20261004.tar.gz.008.csv](v-cut-typed-20261004.tar.gz.008.csv), [v-cut-typed-20261004.tar.gz.009.csv](v-cut-typed-20261004.tar.gz.009.csv), [v-cut-typed-20261004.tar.gz.010.csv](v-cut-typed-20261004.tar.gz.010.csv).
