# rt-pending-entry-image-20261015-01

Recorded 2026-10-10 from `results/rt-pending-entry-image-20261015-01`. Run date 2026-10-15 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/native-entry/pending-link-analysis.md](../../archive/experiments/rt-component-runtime/native-entry/pending-link-analysis.md):

> - `results/rt-pending-entry-image-20261015-01/`: recovered native link inputs,
>   failed links/BTF generation, final L1 image commands and kernel publication.
> - `results/rt-busybox-pending-link-20261015-01/`: separate native and compiled
>   four-vCPU, 1-GiB KVM guests, original source, emitted objects and verifier logs.
> - `results/rt-pending-link-regression-20261015-01/`: a fresh separate
>   native/compiled pair for the preceding eight groups on the rebuilt L1.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-pending-entry-image-20261015-01/rt-pending-relink.log.gz`: RuntimeError:  symbol: ktime_get_resolution_ns
- `rt-pending-entry-image-20261015-01/rt-pending-relink.log.gz`: ld.lld-18: error: duplicate symbol: ktime_get_with_offset
- `rt-pending-entry-image-20261015-01/correct-export-slub-first.o.log.gz`: "reason": "live source mapping, register type or removed-argument contract is unsupported",
- `rt-pending-entry-image-20261015-01/rt-pending-relink.log.gz`: raise RuntimeError(result.stderr.decode(errors="replace")[-2000:])
- `rt-pending-entry-image-20261015-01/image-final/linux-final-link.log.gz`: removed VAR 29641 TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=549480 size=8 source_size=8 matches=0
- `rt-pending-entry-image-20261015-01/image-final/linux-final-link.log.gz`: kept 66082 types; removed 579 invalid allocation descriptions
- `rt-pending-entry-image-20261015-01/image-final/linux-zoffset-symbols.log.gz`: 00000000002dfe00 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 126 regular files and read 114 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-pending-entry-image-20261015-01.001.csv](rt-pending-entry-image-20261015-01.001.csv).
