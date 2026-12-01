# rt-busybox-rseq-entry-20261014-01

Recorded 2026-10-10 from `results/rt-busybox-rseq-entry-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/rseq-entry/analysis.md](../../archive/experiments/rt-component-runtime/rseq-entry/analysis.md):

> - `results/rt-busybox-rseq-entry-20261014-01/`: canonical selected original and
>   WK row inspection only; no KVM execution.
> - `...-02/`: native guest's independent kprobe could not register (ENOENT);
>   stopped before workload. The linked call had also been folded to a constant.
> - `...-03/`: mounting tracefs did not fix the same kprobe failure. Inspection
>   established this image has KPROBES disabled; no source execution result.
> - `...-04/`: separate compilation exposed the physical pointer/scalar import
>   mismatch. Host refusal before any KVM guest.
> - `...-05/`: repaired link retained its direct source call, but a kernel
>   execution breakpoint refused EINVAL before workload. The x86 implementation
>   also requires KPROBES for kernel execution breakpoints (and its execution
>   length contract is sizeof(long), not the attempted1). No breakpoint result
>   or native-body count is inferred from that failure.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-busybox-rseq-entry-20261014-01/wk-selection.json.gz`: failed_subprogram=null
- `rt-busybox-rseq-entry-20261014-01/wk-selection.json.gz`: admitted=true
- `rt-busybox-rseq-entry-20261014-01/wk-selection.json.gz`: own_body_evidence.verdict=admitted
- `rt-busybox-rseq-entry-20261014-01/wk-selection.json.gz`: subprogram_verdicts[0].subprogram=1
- `rt-busybox-rseq-entry-20261014-01/wk-selection.json.gz`: subprogram_verdicts[0].verdict=admitted
- `rt-busybox-rseq-entry-20261014-01/wk-selection.json.gz`: verdict_cache_key=c62a99d8065f5d4a4e9193e98b013349cd5a450a3c4c6d9d15e584493763b2da

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-busybox-rseq-entry-20261014-01.001.csv](rt-busybox-rseq-entry-20261014-01.001.csv).
