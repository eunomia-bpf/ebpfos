# rt-pcpu-arrivals-20261012-04.tar.gz

Recorded 2026-10-10 from `results/rt-pcpu-arrivals-20261012-04.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/pcpu-arrivals-analysis.md](../../archive/experiments/rt-component-runtime/pcpu-arrivals-analysis.md):

> Run 01 builds and executes the
> arrival-enabled graph. Run 02
> rebuilds the default graph without arrivals: the original 225 observations,
> 368 calls and eight publications still match. Run 04
> reuses run 01's unchanged component object and native source objects, with the
> stronger expected-input checks in the observation controller. All complete
> normalized storage, input, source and journal tables match between separate
> native/eBPF guests. Large hex dumps remain compressed in raw results.

Recorded command/input/tool observations:

- `rt-pcpu-arrivals-20261012-04/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct 11 23:48:08 UTC 2026
- `rt-pcpu-arrivals-20261012-04/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct 11 23:48:08 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-pcpu-arrivals-20261012-04/summary.json.gz`: failures=0
- `rt-pcpu-arrivals-20261012-04/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-pcpu-arrivals-20261012-04/compiled/rt_layout_manager-verifier.log.gz`: stack depth 32+0+0+0+8+0+24+0+0+0+0+32+0+0+32+0+0+0+8+0+0+56+40+0
- `rt-pcpu-arrivals-20261012-04/compiled/rt_layout_manager-verifier.log.gz`: processed 10982 insns (limit 1000000) max_states_per_insn 5 total_states 469 peak_states 447 mark_read 0
- `rt-pcpu-arrivals-20261012-04/compiled-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3245526 (timeout)
- `rt-pcpu-arrivals-20261012-04/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-pcpu-arrivals-20261012-04/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 70 regular files and read 45 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-pcpu-arrivals-20261012-04/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pcpu-arrivals-20261012-04/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pcpu-arrivals-20261012-04/compiled/arrival-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pcpu-arrivals-20261012-04/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pcpu-arrivals-20261012-04/compiled/export.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pcpu-arrivals-20261012-04/compiled/arrivals.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pcpu-arrivals-20261012-04/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pcpu-arrivals-20261012-04/compiled/ordinary-times.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

18 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-pcpu-arrivals-20261012-04.tar.gz.001.csv](rt-pcpu-arrivals-20261012-04.tar.gz.001.csv).
