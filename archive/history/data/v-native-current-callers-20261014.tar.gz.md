# v-native-current-callers-20261014.tar.gz

Recorded 2026-10-10 from `results/v-native-current-callers-20261014.tar.gz`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/LOADER-METADATA-20261014.md](../../../experiments/v-verifier/LOADER-METADATA-20261014.md):

> Raw: `results/v-native-current-callers-20261014/`; `checks.tar.gz` retains recipes, sources, plugins, selected units and objects. **280 original-body KVM loads** cover both contract arms before/after the metadata fix. Both use current committed U input producers and real callee bodies, with unchanged Linux bodies, field table and budgets. No whole-image preparation/run. Base `078c88e65`, WK200028 image `51a53f1c3344`, four CPUs/4 GiB.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-native-current-callers-20261014/differential/before-execution.txt.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `v-native-current-callers-20261014/differential/before-execution.txt.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `v-native-current-callers-20261014/source.json.gz`: wk_identity.admitted_baseline=/workspaces/repository/results/wk-busybox-open-scope-20261014T181433Z
- `v-native-current-callers-20261014/source.json.gz`: wk_identity.compiler.loop-counts.so=9671eb6a83aa1b1c021f435753d075350bf9d3edf0512a03271dbe579450415f
- `v-native-current-callers-20261014/differential/before-execution.txt.gz`: libbpf: failed to load object '/program.o'
- `v-native-current-callers-20261014/differential/license-before-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 2473592 (timeout)
- `v-native-current-callers-20261014/summary.json.gz`: differential_mismatches=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 314 regular files and read 23 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-native-current-callers-20261014.tar.gz.001.csv](v-native-current-callers-20261014.tar.gz.001.csv), [v-native-current-callers-20261014.tar.gz.002.csv](v-native-current-callers-20261014.tar.gz.002.csv), [v-native-current-callers-20261014.tar.gz.003.csv](v-native-current-callers-20261014.tar.gz.003.csv), [v-native-current-callers-20261014.tar.gz.004.csv](v-native-current-callers-20261014.tar.gz.004.csv), [v-native-current-callers-20261014.tar.gz.005.csv](v-native-current-callers-20261014.tar.gz.005.csv), [v-native-current-callers-20261014.tar.gz.006.csv](v-native-current-callers-20261014.tar.gz.006.csv), [v-native-current-callers-20261014.tar.gz.007.csv](v-native-current-callers-20261014.tar.gz.007.csv).
