# i-embedded-var-btf-20261005.tar.gz

Recorded 2026-10-10 from `results/i-embedded-var-btf-20261005.tar.gz`. Run date 2026-10-05 (name); lane I; stored allocation 6,721,536 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md](../../../docs/history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md):

> Raw controls, commands, guest evidence, matching-input manifest and candidate
> inventories: **`results/i-embedded-var-btf-20261005.tar.gz`**. Large images/IR
> remain only in the cited canonical directory; own completed builds/guests are
> retired after archival. Six host regressions pass; product Python/regex added
> or restored **0 / 0**. Candidate inventory for the new 997 roots is **216 sites /
> 140 roots, min 0 / median 15 / max 807**, 15 static / 96 ops / 105 type.

Recorded command/input/tool observations:

- `i-embedded-var-btf-20261005/control/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #18 SMP PREEMPT Mon Oct  5 16:19:58 UTC 2026
- `i-embedded-var-btf-20261005/control/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #18 SMP PREEMPT Mon Oct  5 16:19:58 UTC 2026
- `i-embedded-var-btf-20261005/control-inputs/invalid-features-guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #16 SMP PREEMPT Mon Oct  5 15:49:51 UTC 2026

Observed results (source statements, including failed attempts):

- `i-embedded-var-btf-20261005/boot/build.log`: Ignoring variable '__TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT': DWARF has no matching ELF storage
- `i-embedded-var-btf-20261005/boot/build.log`: Ignoring variable 'TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT': DWARF has no matching ELF storage
- `i-embedded-var-btf-20261005/archive-files.sha256.json`: pin/btf-kind-counts.json=2df5f541a02337b78988ef3c4b7cdecd6dd87236093600bee47e80c60fe2b280
- `i-embedded-var-btf-20261005/boot/build.log`: CC      kernel/panic.o
- `i-embedded-var-btf-20261005/resolved-kvm/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `i-embedded-var-btf-20261005/trace/console.log`: Booting from ROM...ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `i-embedded-var-btf-20261005/trace/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The extract contains 52,124 observation/field/table rows from 39 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 107 regular files and read 94 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- i-embedded-var-btf-20261005/features/feature-bits.tsv: 768 rows disagree with the table header
- i-embedded-var-btf-20261005/features/feature-bits.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-embedded-var-btf-20261005/pin/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-embedded-var-btf-20261005/pin/native-symbols.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-embedded-var-btf-20261005/pin/services.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [i-embedded-var-btf-20261005.tar.gz.001.csv](i-embedded-var-btf-20261005.tar.gz.001.csv), [i-embedded-var-btf-20261005.tar.gz.002.csv](i-embedded-var-btf-20261005.tar.gz.002.csv), [i-embedded-var-btf-20261005.tar.gz.003.csv](i-embedded-var-btf-20261005.tar.gz.003.csv), [i-embedded-var-btf-20261005.tar.gz.004.csv](i-embedded-var-btf-20261005.tar.gz.004.csv), [i-embedded-var-btf-20261005.tar.gz.005.csv](i-embedded-var-btf-20261005.tar.gz.005.csv), [i-embedded-var-btf-20261005.tar.gz.006.csv](i-embedded-var-btf-20261005.tar.gz.006.csv).
