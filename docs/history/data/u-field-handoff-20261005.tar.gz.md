# u-field-handoff-20261005.tar.gz

Recorded 2026-10-10 from `results/u-field-handoff-20261005.tar.gz`. Run date 2026-10-05 (name); lane U; stored allocation 44,118,016 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The field build now emits every BTF struct ID with the same exact M3 layout
> version and matching scalar member. The prior one-ID condition discarded
> fields when identical BTF records appeared twice. On the same matching-image
> R cut table (1,031 selected units) and M3 ownership file, the before/after
> candidate output is **381 / 153 programs → 423 / 160 programs**: 44 rows
> added, two removed when another component candidate made one program
> multi-owner. This is a candidate table, not an ownership proof or admission.
> The focused four-vCPU guest consumed the C++ generated two-ID numeric file
> for a test-only `task_struct.flags` declaration: undeclared load rejected
> (`fd=-13`), declared load admitted (`fd=3`), and a mismatched file was
> rejected before load. This probe did not attach or execute the program and
> does not assert M3 ownership of `task_struct.flags`. Raw output:
> `results/u-field-handoff-20261005/`. Canonical BPF codegen and admission
> were not rerun; the latest exact-image cut remains **891 / 224** and the
> unified composed count remains unmeasured.

Recorded command/input/tool observations:

- `u-field-handoff-20261005/guest-generated/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Mon Oct  5 02:32:53 UTC 2026
- `u-field-handoff-20261005/guest-wrong-final/guest.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Mon Oct  5 02:32:53 UTC 2026
- `u-field-handoff-20261005/guest-wrong/guest.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Mon Oct  5 02:32:53 UTC 2026

Observed results (source statements, including failed attempts):

- `u-field-handoff-20261005/guest-generated/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-field-handoff-20261005/guest-generated/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-field-handoff-20261005/field-load/0.tsv`: rows=2
- `u-field-handoff-20261005/field-load/programs.tsv`: rows=1
- `u-field-handoff-20261005/fixture-before-fields.tsv`: rows=0
- `u-field-handoff-20261005/fixture-before-imports.tsv`: rows=0
- `u-field-handoff-20261005.tar.gz:artifact-counts`: regular_files=430
- `u-field-handoff-20261005.tar.gz:artifact-counts`: member_bytes=68166368

The extract contains 22,134 observation/field/table rows from 338 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 430 regular files and read 362 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-field-handoff-20261005/field-load/0.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-handoff-20261005/canonical-field-load/14152.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-handoff-20261005/canonical-field-load/13070.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-handoff-20261005/canonical-field-load/12247.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-handoff-20261005/canonical-field-load/12595.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-handoff-20261005/canonical-field-load/13499.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-handoff-20261005/canonical-field-load/13218.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-handoff-20261005/canonical-field-load/13061.tsv: no unambiguous named header; cells retained by position, column meanings need review

322 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-field-handoff-20261005.tar.gz.001.csv](u-field-handoff-20261005.tar.gz.001.csv), [u-field-handoff-20261005.tar.gz.002.csv](u-field-handoff-20261005.tar.gz.002.csv), [u-field-handoff-20261005.tar.gz.003.csv](u-field-handoff-20261005.tar.gz.003.csv).
