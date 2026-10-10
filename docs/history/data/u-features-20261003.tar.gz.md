# u-features-20261003.tar.gz

Recorded 2026-10-10 from `results/u-features-20261003.tar.gz`. Run date 2026-10-03 (name); lane U; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/SECTION-CONVENTIONS-GUEST-FEATURES.md](../../../experiments/u-imports/SECTION-CONVENTIONS-GUEST-FEATURES.md):

> The capture's guest log, bit vector, image hash, and exit code are under
> `results/u-features-20261003/guest4/`. Its vector is byte-identical to the
> one used by the canonical replay (SHA-256
> `23b56099f09353e1eef1ea64929b5a227a34186724d585cc379d0f57eca61d91`). Extracted
> `copy_fpstate_to_sigframe` IR passed LLVM verification with the now-selected
> `call rep_stos_alternative`, both outer fault labels, and the type-3
> exception entry; its active assembly is in
> `results/u-sections-20261003/fsrs-real-shape.txt`.

Recorded command/input/tool observations:

- `u-features-20261003/guest/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `u-features-20261003/guest3/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `u-features-20261003/guest2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `u-features-20261003/guest/guest.log`: load BPF object failed
- `u-features-20261003/guest/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-features-20261003/guest/qemu-exit-code.txt`: 0
- `u-features-20261003/guest/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-features-20261003/guest4/feature-bits.tsv`: rows=771
- `u-features-20261003.tar.gz:artifact-counts`: regular_files=19
- `u-features-20261003.tar.gz:artifact-counts`: member_bytes=74520

The extract contains 9,282 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 19 regular files and read 16 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-features-20261003/guest3/feature-bits.tsv: 768 rows disagree with the table header
- u-features-20261003/guest3/feature-bits.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-features-20261003/guest2/feature-bits.tsv: 768 rows disagree with the table header
- u-features-20261003/guest2/feature-bits.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-features-20261003/guest4/feature-bits.tsv: 768 rows disagree with the table header
- u-features-20261003/guest4/feature-bits.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-features-20261003.tar.gz.001.csv](u-features-20261003.tar.gz.001.csv).
