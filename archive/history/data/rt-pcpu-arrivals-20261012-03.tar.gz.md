# rt-pcpu-arrivals-20261012-03.tar.gz

Recorded 2026-10-10 from `results/rt-pcpu-arrivals-20261012-03.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/pcpu-arrivals-analysis.md](../../archive/experiments/rt-component-runtime/pcpu-arrivals-analysis.md):

> A controller error must also terminate the acknowledged producer before
> waiting for it; otherwise the producer can keep waiting for an acknowledgement
> the exited controller will never send. Run 03
> deliberately gives the native controller an invalid mode. It returns the expected
> 2, the producer terminates, and KVM output is collected. This is a transport
> failure control, not source execution or an admission result.

Recorded command/input/tool observations:

- `rt-pcpu-arrivals-20261012-03/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct 11 23:48:08 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-pcpu-arrivals-20261012-03/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-pcpu-arrivals-20261012-03/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-pcpu-arrivals-20261012-03/native-serial.log.gz`: PROTO_RESULTS_BEGIN
- `rt-pcpu-arrivals-20261012-03/native-serial.log.gz`: PROTO_RESULTS_END

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 20 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-pcpu-arrivals-20261012-03.tar.gz.001.csv](rt-pcpu-arrivals-20261012-03.tar.gz.001.csv).
