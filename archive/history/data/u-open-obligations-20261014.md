# u-open-obligations-20261014

Recorded 2026-10-10 from `results/u-open-obligations-20261014`. Run date 2026-10-14 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/source-cpu-write-authority-20261014/analysis.md](../../archive/experiments/u-imports/source-cpu-write-authority-20261014/analysis.md):

> Raw is compressed under **`results/u-open-obligations-20261014/`**. The seven
> ELFs are restored byte-for-byte from WK's retained objects, rather than
> recompiled for the comparison. Both arms use the same loader, stronger L1
> image, four CPUs, 4096 MiB and unchanged limits. Before uses WK's original
> named authority rows. After adds only rows derived from the seven recovered
> source units. The final 14 terminal receipts are in `scope-*`; the one
> admission processes 16 instructions. `authority-pairs.json.gz` retains all
> object hashes and exact new rows. Source restoration, preparation, load and
> readback are reproducible with the adjacent scripts. No whole-image analysis
> or batch ran in U.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-open-obligations-20261014/scope-12404-after.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EACCES
- `u-open-obligations-20261014/scope-12404-after.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EACCES
- `u-open-obligations-20261014/scope-12404-after.load.log.gz`: libbpf: failed to load object '/12404-after.o'
- `u-open-obligations-20261014/initial-source-query/scope-1340-after.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EACCES
- `u-open-obligations-20261014/initial-source-query/scope-1340-after.load.log.gz`: libbpf: failed to load object '/1340-after.o'
- `u-open-obligations-20261014/initial-checksum-control/words-bpf-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 1622873 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 232 regular files and read 86 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-open-obligations-20261014.001.csv](u-open-obligations-20261014.001.csv).
