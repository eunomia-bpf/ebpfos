# u-cut-barriers-20261004.tar.gz

Recorded 2026-10-10 from `results/u-cut-barriers-20261004.tar.gz`. Run date 2026-10-04 (name); lane U; stored allocation 12,021,760 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/CUT-BARRIERS.md](../../../experiments/u-imports/CUT-BARRIERS.md):

> Raw tables, compiler outputs and KVM logs are in
> `results/u-cut-barriers-20261004/`, including `baseline-decision-table.tsv`,
> `decision-table.tsv`, `full-guest/`, `kop-target-guest/`,
> `map-target-guest/`, and `spin-fallback-guest/`. The guest image SHA-256 is
> `290bfa776d8feb92106ecd7426152d8d6f0d9b8bd373e8afb63cc213b984bab6`.

Recorded command/input/tool observations:

- `u-cut-barriers-20261004/full-guest/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 08:52:07 UTC 2026
- `u-cut-barriers-20261004/full-guest/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 08:52:07 UTC 2026
- `u-cut-barriers-20261004/full-guest/guest-3/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 08:52:07 UTC 2026

Observed results (source statements, including failed attempts):

- `u-cut-barriers-20261004/full-guest/guest-6/guest.log`: libbpf: object '13030__unit__cl': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `u-cut-barriers-20261004/full-guest/guest-6/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `u-cut-barriers-20261004/decision-table.tsv`: rows=693
- `u-cut-barriers-20261004/decision-table.tsv`: counts.terminal_kind.libbpf_open=206
- `u-cut-barriers-20261004/decision-table.tsv`: counts.terminal_kind.verifier=468
- `u-cut-barriers-20261004.tar.gz:artifact-counts`: member_bytes=54213777
- `u-cut-barriers-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=26
- `u-cut-barriers-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=31

The extract contains 68,291 observation/field/table rows from 38 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 253 regular files and read 147 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-cut-barriers-20261004/feature-bits.tsv: 768 rows disagree with the table header
- u-cut-barriers-20261004/feature-bits.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-cut-barriers-20261004.tar.gz.001.csv](u-cut-barriers-20261004.tar.gz.001.csv), [u-cut-barriers-20261004.tar.gz.002.csv](u-cut-barriers-20261004.tar.gz.002.csv), [u-cut-barriers-20261004.tar.gz.003.csv](u-cut-barriers-20261004.tar.gz.003.csv), [u-cut-barriers-20261004.tar.gz.004.csv](u-cut-barriers-20261004.tar.gz.004.csv), [u-cut-barriers-20261004.tar.gz.005.csv](u-cut-barriers-20261004.tar.gz.005.csv), [u-cut-barriers-20261004.tar.gz.006.csv](u-cut-barriers-20261004.tar.gz.006.csv), [u-cut-barriers-20261004.tar.gz.007.csv](u-cut-barriers-20261004.tar.gz.007.csv), [u-cut-barriers-20261004.tar.gz.008.csv](u-cut-barriers-20261004.tar.gz.008.csv).
