# rt-random-native-image-20261015-01

Recorded 2026-10-10 from `results/rt-random-native-image-20261015-01`. Run date 2026-10-15 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/native-entry/random-link-analysis.md](../../archive/experiments/rt-component-runtime/native-entry/random-link-analysis.md):

> - `results/rt-random-native-image-20261015-01/`: initial native registration link.
> - `results/rt-busybox-random-link-20261015-01/`: complete native workload and real compiled load refusal; no replacement credit.
> - `results/rt-random-native-registry-20261015-01/`: KVM registration readback.
> - `results/rt-random-filter-diagnostic-20261015-01/` and `-02/`: exact context and rejecting-filter diagnostics, with temporary sources.
> - `results/rt-random-native-image-20261015-02/`: repaired scoped link, retained images/native objects and round-trip archive readback.
> - `results/rt-busybox-random-link-20261015-02/`: final native/compiled pair, source and compiler snapshots, failed initial report and final extraction.
> - `results/rt-random-link-regression-20261015-01/`: fresh preceding native/compiled pair on the repaired image.
> - `results/rt-random-filter-contexts-20261015-01/` and `-02/`: initial and corrected context controls; only the second receives template-check credit.

Recorded command/input/tool observations:

- `rt-random-native-image-20261015-01/kernel-source.log.gz`: /* all clang versions usable with the kernel support KASAN ABI version 5 */
- `rt-random-native-image-20261015-01/kernel-source.log.gz`: /* Used for emulating ABI behavior of previous Linux versions: */
- `rt-random-native-image-20261015-01/kernel-source.log.gz`: # version here. It is the same as the clang version, and

Observed results (source statements, including failed attempts):

- `rt-random-native-image-20261015-01/kernel-source.log.gz`: * Deal with bootloaders which fail to initialize unknown fields in
- `rt-random-native-image-20261015-01/kernel-source.log.gz`: enum bug_trap_type handle_cfi_failure(struct pt_regs *regs);
- `rt-random-native-image-20261015-01/retained-members.log.gz`: /var/tmp/sc-native-inline-cr4-20261012/image/kernel/panic.o
- `rt-random-native-image-20261015-01/kernel-source.log.gz`: * If mwait/monitor is unsupported, C_C1_FFH and
- `rt-random-native-image-20261015-01/kernel-source.log.gz`: *   - Hypercall number is passed in R8 register.
- `rt-random-native-image-20261015-01/link/linux-final-link.log.gz`: removed VAR 29641 TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=549480 size=8 source_size=8 matches=0
- `rt-random-native-image-20261015-01/link/linux-final-link.log.gz`: kept 66082 types; removed 579 invalid allocation descriptions
- `rt-random-native-image-20261015-01/link/linux-zoffset-symbols.log.gz`: 00000000002dfcd0 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 40 regular files and read 36 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-random-native-image-20261015-01/restored-archive.log.gz: text exceeded the reader limit; its size is recorded in the CSV

CSV extracts: [rt-random-native-image-20261015-01.001.csv](rt-random-native-image-20261015-01.001.csv), [rt-random-native-image-20261015-01.002.csv](rt-random-native-image-20261015-01.002.csv), [rt-random-native-image-20261015-01.003.csv](rt-random-native-image-20261015-01.003.csv).
