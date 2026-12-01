# u-remote-regressions-20261011.tar.gz

Recorded 2026-10-10 from `results/u-remote-regressions-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-20261011T175901Z-guest-cache-context.md](../../../docs/history/wk-runs/wk-20261011T175901Z-guest-cache-context.md):

> U's published remote regression replay/CSV, raw `results/u-remote-regressions-20261011/`, uses the same L1 image, loader and field-authority table, with four CPUs but **1,024 MiB**, versus WK's unchanged **four CPUs / 4,096 MiB**. Its actual QEMU command records that difference. `init_cea_offsets`'s complete loaded ELF is byte-identical to WK's, SHA256 `2d671df9ca18c6343818ad89898575ff2d5d388f5db9e9006d1c64e4f66d0779`; `nr_processes`'s ELF differs (`655c43a6b8ca…` versus `bff19deb8ea9…`). These focused outcomes cannot fill WK's unchanged-configuration full-run rows. No verdict is imported and no formerly admitted function is newly declared recovered or rejected here.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-remote-regressions-20261011/init_cea_offsets.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-remote-regressions-20261011/init_cea_offsets.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-remote-regressions-20261011/init_cea_offsets.log.gz`: libbpf: failed to load object '/init_cea_offsets.o'
- `u-remote-regressions-20261011/nr_processes.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-remote-regressions-20261011/nr_processes.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-remote-regressions-20261011/nr_processes.log.gz`: libbpf: failed to load object '/nr_processes.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 25 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-remote-regressions-20261011.tar.gz.001.csv](u-remote-regressions-20261011.tar.gz.001.csv).
