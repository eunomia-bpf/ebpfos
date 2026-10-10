# q-kop-catalog-encoding-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-catalog-encoding-20261005.tar.gz`. Run date 2026-10-05 (name); lane Q; stored allocation 958,464 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> Fresh inventory of the matching `20261005-de109b8a1` cohort reproduces the
> recorded forms/readiness byte-for-byte. All 1,015 root form counts are
> unchanged: 879 blocked and 136 clear, using the same recorded lowering table
> and 29 matching-image IDs. No full codegen/admission/composed census was
> repeated. **Measured movement: roots unblocked +0; no new admission or
> composed-function gain established.**
>
> Raw source snapshots, benchmark, tests, emitted data, canonical comparison
> and guest output: `results/q-kop-catalog-encoding-20261005/`. Temporary image,
> VM filesystem and initramfs were removed; raw form/readiness TSVs compressed.
>
> <a id="status-remove-obsolete-optional-reports-on-directory-reuse-2026-10-05"></a>
> ## Remove obsolete optional reports on directory reuse (2026-10-05)

Recorded command/input/tool observations:

- `q-kop-catalog-encoding-20261005/kvm/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 01:16:38 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-catalog-encoding-20261005/executed.tsv`: counts.first_failure.=1015
- `q-kop-catalog-encoding-20261005/executed.tsv`: outcomes[0].first_failure=
- `q-kop-catalog-encoding-20261005/data/opcode-manifest.tsv`: rows=20
- `q-kop-catalog-encoding-20261005/data/opcode-manifest.tsv`: counts.mc_opcode.PAUSE=1
- `q-kop-catalog-encoding-20261005/data/opcode-manifest.tsv`: counts.mc_opcode.PUSHF64=1
- `q-kop-catalog-encoding-20261005.tar.gz:artifact-counts`: member_bytes=2582238
- `q-kop-catalog-encoding-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1
- `q-kop-catalog-encoding-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The extract contains 18,187 observation/field/table rows from 21 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 76 regular files and read 38 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- q-kop-catalog-encoding-20261005/ready.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-catalog-encoding-20261005/kvm/ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-catalog-encoding-20261005.tar.gz.001.csv](q-kop-catalog-encoding-20261005.tar.gz.001.csv), [q-kop-catalog-encoding-20261005.tar.gz.002.csv](q-kop-catalog-encoding-20261005.tar.gz.002.csv).
