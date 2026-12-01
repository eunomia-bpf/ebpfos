# sc-key-destinations-20261013

Recorded 2026-10-10 from `results/sc-key-destinations-20261013`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/CPU-KEY-DESTINATIONS-20261013.md](../../archive/experiments/sc-static-calls/CPU-KEY-DESTINATIONS-20261013.md):

> Key CSV; compressed raw:
> `results/sc-key-destinations-20261013/evidence.tar.gz`.
> The query reads canonical and WK `184705` IR in place and materializes only
> `smp_call_function_single`, `smp_call_function_many_cond`,
> `smp_call_function_single_async` and `on_each_cpu_cond_mask`.
> This is source effect discovery, with no KVM differential or closed target set.
> Crossing spans, unknown selectors, remote-CPU addresses and missing source
> storage contracts remain unresolved. CPU-selected keys retain their producers.
> Priority ranking still leads with
> `__const_udelay`; AMD branch-add/x86 idle reach 841 BusyBox / 1,579 CORE /
> 14,944 image roots each, overlapping. WK alone measures the next recipe;
> last completed counts remain **3,231 admitted / 2,987 closure-complete**.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-key-destinations-20261013/parent-publication.json.gz`: content_sha256.tools/componentizer/static_calls/pass.cpp=fc884cd100dc09553002f8b25c5fa902adf4d384f36e044913b49cc37baa8817

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-key-destinations-20261013.001.csv](sc-key-destinations-20261013.001.csv).
