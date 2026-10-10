# u-field-access-20261005.tar.gz

Recorded 2026-10-10 from `results/u-field-access-20261005.tar.gz`. Run date 2026-10-05 (name); lane U; stored allocation 322,162,688 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> This rebuilt image has different BTF numeric IDs from the pinned image.
> **127** frozen objects encode a stale kfunc ID; none of those was admitted,
> and 20 expose it as their first KOperation permission failure. The paired
> run measures the declaration effect but is not an exact-image canonical set
> result. The latest exact-image result remains **891 compiled / 224 admitted**,
> with **165** native permission, **0** exclusive-map, and **0** unregistered
> KOperation first failures. The declaration moved the paired result by
> **0 compiled / 0 admitted**. The latest separate composition remains
> 26 substituted / 23 exercised; it was not rerun. Synthetic-entry admission
> is not live execution; arena compatibility provides isolation, not
> verification. Raw guest logs, decision tables and hashes are under
> `results/u-field-access-20261005/`.

Recorded command/input/tool observations:

- `u-field-access-20261005/full-control/guest-6/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #7 SMP PREEMPT Mon Oct  5 00:49:18 UTC 2026
- `u-field-access-20261005/full-control/guest-5/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #7 SMP PREEMPT Mon Oct  5 00:49:18 UTC 2026
- `u-field-access-20261005/full-control/guest-3/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #7 SMP PREEMPT Mon Oct  5 00:49:18 UTC 2026

Observed results (source statements, including failed attempts):

- `u-field-access-20261005/focused-cut/coverage.tsv`: counts.first_failure.verifier_pointer_type=1
- `u-field-access-20261005/focused-cut/coverage.tsv`: outcomes[0].first_failure=verifier_pointer_type
- `u-field-access-20261005/focused-cut/coverage.tsv`: rows=1
- `u-field-access-20261005.tar.gz:artifact-counts`: regular_files=2385
- `u-field-access-20261005.tar.gz:artifact-counts`: member_bytes=875174082
- `u-field-access-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1786

The extract contains 54,505 observation/field/table rows from 448 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,385 regular files and read 566 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-field-access-20261005/full-grant/field-access/13070.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-access-20261005/full-grant/field-access/12247.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-access-20261005/full-grant/field-access/12595.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-access-20261005/full-grant/field-access/3227.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-access-20261005/full-grant/field-access/13499.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-access-20261005/full-grant/field-access/13061.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-access-20261005/full-grant/field-access/3442.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-access-20261005/full-grant/field-access/17537.tsv: no unambiguous named header; cells retained by position, column meanings need review

402 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-field-access-20261005.tar.gz.001.csv](u-field-access-20261005.tar.gz.001.csv), [u-field-access-20261005.tar.gz.002.csv](u-field-access-20261005.tar.gz.002.csv), [u-field-access-20261005.tar.gz.003.csv](u-field-access-20261005.tar.gz.003.csv), [u-field-access-20261005.tar.gz.004.csv](u-field-access-20261005.tar.gz.004.csv), [u-field-access-20261005.tar.gz.005.csv](u-field-access-20261005.tar.gz.005.csv), [u-field-access-20261005.tar.gz.006.csv](u-field-access-20261005.tar.gz.006.csv).
