# u-prefix-locals-20261013.tar.gz

Recorded 2026-10-10 from `results/u-prefix-locals-20261013.tar.gz`. Run date 2026-10-13 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/prefix-locals-20261013.md](../../archive/experiments/u-imports/prefix-locals-20261013.md):

> 100-row extract,
> orchestration,
> extractor.
> Compressed raw: `results/u-prefix-locals-20261013/`. Only selected existing
> source units and fixtures were used; no whole-image batch or canonical
> IR/BTF/image copy.

Recorded command/input/tool observations:

- `u-prefix-locals-20261013/initial-versions.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `u-prefix-locals-20261013/versions.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `u-prefix-locals-20261013/initial-prefix-bpf-group-execute.log.gz`: libbpf: prog 'acpi_argument_entry': BPF program load failed: -EINVAL
- `u-prefix-locals-20261013/initial-prefix-bpf-group-execute.log.gz`: libbpf: prog 'acpi_argument_entry': failed to load: -EINVAL
- `u-prefix-locals-20261013/completed-first-prefix-bpf-step-verifier.log.gz`: processed 568 insns (limit 1000000) max_states_per_insn 0 total_states 30 peak_states 30 mark_read 0
- `u-prefix-locals-20261013/prefix-native-execute.log.gz`: RESULT,0,0,0,0,0,0,4294967295,0
- `u-prefix-locals-20261013/prefix-native-execute.log.gz`: RESULT,1,0,0,1,1,0,4294967295,1
- `u-prefix-locals-20261013/prefix-bpf-step-execute.log.gz`: RESULT,7957,65535,65,1,1,0,4294967295,1
- `u-prefix-locals-20261013/prefix-bpf-step-execute.log.gz`: RESULT,7958,65535,65,7,0,0,4294967295,0
- `u-prefix-locals-20261013/prefix-bpf-step-execute.log.gz`: RESULT,7959,65535,65,4294967295,1,0,17,1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 135 regular files and read 106 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-prefix-locals-20261013.tar.gz.001.csv](u-prefix-locals-20261013.tar.gz.001.csv), [u-prefix-locals-20261013.tar.gz.002.csv](u-prefix-locals-20261013.tar.gz.002.csv), [u-prefix-locals-20261013.tar.gz.003.csv](u-prefix-locals-20261013.tar.gz.003.csv), [u-prefix-locals-20261013.tar.gz.004.csv](u-prefix-locals-20261013.tar.gz.004.csv), [u-prefix-locals-20261013.tar.gz.005.csv](u-prefix-locals-20261013.tar.gz.005.csv), [u-prefix-locals-20261013.tar.gz.006.csv](u-prefix-locals-20261013.tar.gz.006.csv).
