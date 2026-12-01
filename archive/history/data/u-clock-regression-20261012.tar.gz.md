# u-clock-regression-20261012.tar.gz

Recorded 2026-10-10 from `results/u-clock-regression-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/clock-progress-20261012.md](../../archive/experiments/u-imports/clock-progress-20261012.md):

> Key CSV; compressed raw
> `results/u-clock-regression-20261012/` retains both comparisons, native/BPF
> outputs, exact derived inputs, objects, compiler code and commands. Canonical
> IR, BTF and images are read in place. LLVM18.1.3/BPF v3; L1 image
> `537ff702503673968d16bad4a5c1b271692e0a2e397764b04bde88f31aa7a9b6`,
> native image
> `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
> `clock-progress-20261012.py` extracts the measured
> verdicts, checks ordered full-state equality and compresses derived inputs.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-clock-regression-20261012/current-load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-clock-regression-20261012/current-load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-clock-regression-20261012/clock-progress-bpf-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3508303 (timeout)
- `u-clock-regression-20261012/source-progress.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-clock-regression/loop-counts.so", "-passes=ebpfos-source-loop-progress,verify", "/workspaces/repository/.build/u-clock-regression/extracted/6433.bc", "-o", "/workspaces/repository/.build/u-clock-regression/after/source.bc"], "rc": 0}
- `u-clock-regression-20261012/current-load.log.gz`: libbpf: failed to load object '/before.o'
- `u-clock-regression-20261012/clock-progress-native-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3508039 (timeout)
- `u-clock-regression-20261012/diff-source-mark.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-clock-regression/loop-counts.so", "-passes=ebpfos-source-loop-progress,verify", "/workspaces/repository/.build/u-clock-regression/differential/source.bc", "-o", "/workspaces/repository/.build/u-clock-regression/differential/marked.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 85 regular files and read 36 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-clock-regression-20261012.tar.gz.001.csv](u-clock-regression-20261012.tar.gz.001.csv).
