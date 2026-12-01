# u-cpu-pointer-compare-20261015

Recorded 2026-10-10 from `results/u-cpu-pointer-compare-20261015`. Run date 2026-10-15 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/cpu-compare-choices-20261015/analysis.md](../../archive/experiments/u-imports/cpu-compare-choices-20261015/analysis.md):

> Raw evidence is retained compressed in
> `results/u-cpu-pointer-compare-20261015/`: both complete compiler arms,
> original extracted inputs, actual native subsets, 52 host controls,
> initial traversal interruption and unsuccessful initial `-lbpf` link,
> final plugin, objects/writer tables and KVM command/serial/receipts. The final
> build links the same installed `libbpf.so.1` used by WK's plugins. Source and
> derived archives preserve the exact compiler inputs. After source/evidence commit **db67db0ce** was pushed, the archived two ELF
> and writer hashes and all three changed compiler/test source files were checked
> against the build. The sole **48,825,019-byte** U build was then deleted; raw
> evidence remains (`cleanup.json.gz`). Annotations +0, total1. Containing WK acceptance pending.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-cpu-pointer-compare-20261015/scope-2718.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EACCES
- `u-cpu-pointer-compare-20261015/scope-2718.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EACCES
- `u-cpu-pointer-compare-20261015/scope-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 2654659 (timeout)
- `u-cpu-pointer-compare-20261015/initial-block-split-hang.json.gz`: elapsed_seconds=100
- `u-cpu-pointer-compare-20261015/scope-2739.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-cpu-pointer-compare-20261015/scope-2739.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-cpu-pointer-compare-20261015/scope-2739.load.log.gz`: libbpf: failed to load object '/2739.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 95 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-cpu-pointer-compare-20261015.001.csv](u-cpu-pointer-compare-20261015.001.csv).
