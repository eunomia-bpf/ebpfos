# q-feature-effect-canonical-20261004.tar.gz

Recorded 2026-10-10 from `results/q-feature-effect-canonical-20261004.tar.gz`. Run date 2026-10-04 (name); lane Q; stored allocation 186,425,344 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The completed paired 1,031-root census uses the pinned
> `/workspaces/canonical/20261004-f696333e3/` image and IR, compiler snapshot
> `0221e44a`, the same P plugin, image-derived KOperation IDs, and the exact
> baseline loader binary. The lowering table is the baseline
> `cut/ready-koperations/lowering-table.tsv` (SHA-256
> `9aed74a311d61fed354286659f2dfcf3009b32668f73eae7e61e7ce45de2f65c`).
> The only initial compiler difference is the boot-feature effect fold in
> `0d1227e5`. Raw inputs, nine four-vCPU KVM batch logs, coverage, and source
> body audits are in `results/q-feature-effect-canonical-20261004/`. An initial
> incomplete attempt using the source table was excluded and is recorded as
> such; it contributes no counts.

Recorded command/input/tool observations:

- `q-feature-effect-canonical-20261004/tlb-retry-kvm/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `q-feature-effect-canonical-20261004/run/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `q-feature-effect-canonical-20261004/run/guests/4/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `q-feature-effect-canonical-20261004/feature-only-coverage.tsv`: counts.first_failure.unresolved_external_btf=43
- `q-feature-effect-canonical-20261004/feature-only-coverage.tsv`: counts.first_failure.unmapped_x86_operation=89
- `q-feature-effect-canonical-20261004/feature-only-coverage.tsv`: rows=1031
- `q-feature-effect-canonical-20261004.tar.gz:artifact-counts`: member_bytes=264340471
- `q-feature-effect-canonical-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=6
- `q-feature-effect-canonical-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=20

The extract contains 75,106 observation/field/table rows from 46 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 300 regular files and read 208 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- q-feature-effect-canonical-20261004/scope-repair-executable-comparison.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-feature-effect-canonical-20261004/run/whole-ready-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-feature-effect-canonical-20261004/tlb-debug-run/whole-ready-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-feature-effect-canonical-20261004.tar.gz.001.csv](q-feature-effect-canonical-20261004.tar.gz.001.csv), [q-feature-effect-canonical-20261004.tar.gz.002.csv](q-feature-effect-canonical-20261004.tar.gz.002.csv), [q-feature-effect-canonical-20261004.tar.gz.003.csv](q-feature-effect-canonical-20261004.tar.gz.003.csv), [q-feature-effect-canonical-20261004.tar.gz.004.csv](q-feature-effect-canonical-20261004.tar.gz.004.csv), [q-feature-effect-canonical-20261004.tar.gz.005.csv](q-feature-effect-canonical-20261004.tar.gz.005.csv), [q-feature-effect-canonical-20261004.tar.gz.006.csv](q-feature-effect-canonical-20261004.tar.gz.006.csv), [q-feature-effect-canonical-20261004.tar.gz.007.csv](q-feature-effect-canonical-20261004.tar.gz.007.csv), [q-feature-effect-canonical-20261004.tar.gz.008.csv](q-feature-effect-canonical-20261004.tar.gz.008.csv), [q-feature-effect-canonical-20261004.tar.gz.009.csv](q-feature-effect-canonical-20261004.tar.gz.009.csv).
