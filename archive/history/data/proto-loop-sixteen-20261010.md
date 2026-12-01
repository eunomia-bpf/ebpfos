# proto-loop-sixteen-20261010

Recorded 2026-10-10 from `results/proto-loop-sixteen-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 4,874,240 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/loops/loop-sixteen/README.md](../../../experiments/proto/archive/loops/loop-sixteen/README.md):

> **Data/raw:** results.csv, eight rows/5,354 bytes, records
> verdicts, proof counts, sizes, IR widths/constants, generated progress/tests,
> byte comparisons and all sixteen remainder counts.
> results/proto-loop-sixteen-20261010/:
> ~4.4 MiB compressed sources, commands, IR, objects/disassembly, KVM
> serial/archive, verifier logs, translated BPF, comparisons and audit.
> Originals retained until analysis/CSV push; compressed evidence retained
> thereafter. Canonical inputs read in place; no whole-image run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-loop-sixteen-20261010/static_octet_descending-loader.txt.gz`: result mode=4 load_rc=0 errno=22 comparisons=4096 translated_slots=99 jit_bytes=487
- `proto-loop-sixteen-20261010/global_sixteen_descending-loader.txt.gz`: result mode=7 load_rc=0 errno=22 comparisons=4096 translated_slots=108 jit_bytes=526
- `proto-loop-sixteen-20261010/static_sixteen_descending-verifier.txt.gz`: processed 201 insns (limit 1000000) max_states_per_insn 3 total_states 19 peak_states 19 mark_read 0
- `proto-loop-sixteen-20261010/global_octet_descending-loader.txt.gz`: result mode=5 load_rc=0 errno=22 comparisons=4096 translated_slots=99 jit_bytes=487
- `proto-loop-sixteen-20261010:artifact-counts`: regular_files=78
- `proto-loop-sixteen-20261010:artifact-counts`: member_bytes=4639776

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 78 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-loop-sixteen-20261010.001.csv](proto-loop-sixteen-20261010.001.csv), [proto-loop-sixteen-20261010.002.csv](proto-loop-sixteen-20261010.002.csv), [proto-loop-sixteen-20261010.003.csv](proto-loop-sixteen-20261010.003.csv), [proto-loop-sixteen-20261010.004.csv](proto-loop-sixteen-20261010.004.csv), [proto-loop-sixteen-20261010.005.csv](proto-loop-sixteen-20261010.005.csv), [proto-loop-sixteen-20261010.006.csv](proto-loop-sixteen-20261010.006.csv), [proto-loop-sixteen-20261010.007.csv](proto-loop-sixteen-20261010.007.csv), [proto-loop-sixteen-20261010.008.csv](proto-loop-sixteen-20261010.008.csv), [proto-loop-sixteen-20261010.009.csv](proto-loop-sixteen-20261010.009.csv), [proto-loop-sixteen-20261010.010.csv](proto-loop-sixteen-20261010.010.csv), [proto-loop-sixteen-20261010.011.csv](proto-loop-sixteen-20261010.011.csv), [proto-loop-sixteen-20261010.012.csv](proto-loop-sixteen-20261010.012.csv), [proto-loop-sixteen-20261010.013.csv](proto-loop-sixteen-20261010.013.csv), [proto-loop-sixteen-20261010.014.csv](proto-loop-sixteen-20261010.014.csv), [proto-loop-sixteen-20261010.015.csv](proto-loop-sixteen-20261010.015.csv), [proto-loop-sixteen-20261010.016.csv](proto-loop-sixteen-20261010.016.csv), [proto-loop-sixteen-20261010.017.csv](proto-loop-sixteen-20261010.017.csv), [proto-loop-sixteen-20261010.018.csv](proto-loop-sixteen-20261010.018.csv), [proto-loop-sixteen-20261010.019.csv](proto-loop-sixteen-20261010.019.csv), [proto-loop-sixteen-20261010.020.csv](proto-loop-sixteen-20261010.020.csv), [proto-loop-sixteen-20261010.021.csv](proto-loop-sixteen-20261010.021.csv), [proto-loop-sixteen-20261010.022.csv](proto-loop-sixteen-20261010.022.csv), [proto-loop-sixteen-20261010.023.csv](proto-loop-sixteen-20261010.023.csv), [proto-loop-sixteen-20261010.024.csv](proto-loop-sixteen-20261010.024.csv), [proto-loop-sixteen-20261010.025.csv](proto-loop-sixteen-20261010.025.csv), [proto-loop-sixteen-20261010.026.csv](proto-loop-sixteen-20261010.026.csv), [proto-loop-sixteen-20261010.027.csv](proto-loop-sixteen-20261010.027.csv), [proto-loop-sixteen-20261010.028.csv](proto-loop-sixteen-20261010.028.csv), [proto-loop-sixteen-20261010.029.csv](proto-loop-sixteen-20261010.029.csv), [proto-loop-sixteen-20261010.030.csv](proto-loop-sixteen-20261010.030.csv), [proto-loop-sixteen-20261010.031.csv](proto-loop-sixteen-20261010.031.csv), [proto-loop-sixteen-20261010.032.csv](proto-loop-sixteen-20261010.032.csv), [proto-loop-sixteen-20261010.033.csv](proto-loop-sixteen-20261010.033.csv), [proto-loop-sixteen-20261010.034.csv](proto-loop-sixteen-20261010.034.csv), [proto-loop-sixteen-20261010.035.csv](proto-loop-sixteen-20261010.035.csv).
