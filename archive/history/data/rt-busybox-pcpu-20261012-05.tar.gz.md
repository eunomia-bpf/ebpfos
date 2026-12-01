# rt-busybox-pcpu-20261012-05.tar.gz

Recorded 2026-10-10 from `results/rt-busybox-pcpu-20261012-05.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/pcpu-analysis.md](../../archive/experiments/rt-component-runtime/pcpu-analysis.md):

> Raw runs are 02,
> 03,
> 04 and
> 05.
> Attempt/results CSV keeps failures separate from execution.
> Run 02's native comparison completes, but the compiled worker rejects with
> `R1 invalid mem access 'mem_or_null'`: the export lacked formal descriptions
> when the existing memory-contract pass ran. The repaired compiler supplies
> those descriptions before lowering. The existing pass derives the bounded
> writable extent through the internal call and emits its checked contract;
> the exporter adds no trust or nonnull assumption. Run 03 then admits and matches.

Recorded command/input/tool observations:

- `rt-busybox-pcpu-20261012-05/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct 11 23:48:08 UTC 2026
- `rt-busybox-pcpu-20261012-05/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct 11 23:48:08 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-busybox-pcpu-20261012-05/summary.json.gz`: failures=0
- `rt-busybox-pcpu-20261012-05/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-busybox-pcpu-20261012-05/compiled/rt_layout_manager-verifier.log.gz`: stack depth 24+0+0+0+24+0+0+0+32+0+0+0+0+0+40+0+32+56+8+0+0
- `rt-busybox-pcpu-20261012-05/compiled/rt_layout_manager-verifier.log.gz`: processed 10754 insns (limit 1000000) max_states_per_insn 5 total_states 441 peak_states 419 mark_read 0
- `rt-busybox-pcpu-20261012-05/compiled-serial.log.gz`: PROTO_RESULTS_END
- `rt-busybox-pcpu-20261012-05/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-busybox-pcpu-20261012-05/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 62 regular files and read 37 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-busybox-pcpu-20261012-05/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pcpu-20261012-05/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pcpu-20261012-05/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pcpu-20261012-05/compiled/export.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pcpu-20261012-05/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pcpu-20261012-05/compiled/ordinary-times.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pcpu-20261012-05/compiled/transactions.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pcpu-20261012-05/compiled/storage.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-busybox-pcpu-20261012-05.tar.gz.001.csv](rt-busybox-pcpu-20261012-05.tar.gz.001.csv).
