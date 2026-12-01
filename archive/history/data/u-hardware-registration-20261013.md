# u-hardware-registration-20261013

Recorded 2026-10-10 from `results/u-hardware-registration-20261013`. Run date 2026-10-13 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/hardware-registration-20261013.md](../../archive/experiments/u-imports/hardware-registration-20261013.md):

> Raw: `results/u-hardware-registration-20261013/`; six key records.
> No execution differential, new KOperation or annotation; annotations +0 / total1.
> Registration work now waits. U's only active tasks are `_find_next_bit` and
> `pcpu_next_md_free_region`, with real-caller scoped KVM admission required.
> The bitmap's wrapped index lacks an unrestricted finite source bound; the
> allocator's synchronous loop split reaches a nullable metadata-pointer stop.
> These two functions are not claimed admitted.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-hardware-registration-20261013/baseline-registration-initcalls-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 303411 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 25 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-hardware-registration-20261013.001.csv](u-hardware-registration-20261013.001.csv).
