# m2-selected-provider-tail-restored-20261004.tar.gz

Recorded 2026-10-10 from `results/m2-selected-provider-tail-restored-20261004.tar.gz`. Run date 2026-10-04 (name); workstream M2; stored allocation 152,702,976 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/MAP-LEASE.md](../../archive/experiments/u-imports/MAP-LEASE.md):

> The full paired run uses the restored pinned 1,031-function cut at
> `results/m2-selected-provider-tail-restored-20261004/`, whose selected
> objects differ from the earlier 868-object U cut. Both variants load the
> same **869 compiled objects** on the same matching-source four-vCPU KVM
> image, with GCC 13.3-built static libbpf archives frozen before the run.
> The control archive is built from committed libbpf source; the other adds
> the arena-release helper. Both builds use the same tools UAPI header, now
> synced with the component flag in the kernel UAPI. The
> matching image SHA-256 is
> `c6bd1e7993ab1808310c0ecbf0e6808dc64b66d1489ab461e1a00e4508f39eb8`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-selected-provider-tail-restored-20261004/coverage.tsv`: counts.first_failure.unresolved_external_btf=111
- `m2-selected-provider-tail-restored-20261004/coverage.tsv`: counts.first_failure.unmapped_x86_operation=94
- `m2-selected-provider-tail-restored-20261004/coverage.tsv`: rows=1031
- `m2-selected-provider-tail-restored-20261004.tar.gz:artifact-counts`: regular_files=871
- `m2-selected-provider-tail-restored-20261004.tar.gz:artifact-counts`: member_bytes=401789336
- `m2-selected-provider-tail-restored-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=869

The extract contains 3,175 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 871 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-selected-provider-tail-restored-20261004.tar.gz.001.csv](m2-selected-provider-tail-restored-20261004.tar.gz.001.csv).
