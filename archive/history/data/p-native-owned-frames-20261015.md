# p-native-owned-frames-20261015

Recorded 2026-10-10 from `results/p-native-owned-frames-20261015`. Run date 2026-10-15 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [experiments/p-asm-files/native-owned-frames-20261015.md](../../../experiments/p-asm-files/native-owned-frames-20261015.md).

Recorded command/input/tool observations:

- `p-native-owned-frames-20261015/owned-frames-negative/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-owned-frames-20261015/owned-frames/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-owned-frames-20261015/owned-frames-before/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-owned-frames-20261015/targets.log.gz`: /tmp/p-native-owned-frames-20261015/poc/native-image.c:5:21: error: use of undeclared identifier '__noinline__'
- `p-native-owned-frames-20261015/targets.log.gz`: /tmp/p-native-owned-frames-20261015/poc/native-image.c:6:21: error: use of undeclared identifier '__noinline__'
- `p-native-owned-frames-20261015/targets-retry.log.gz`: /tmp/p-native-owned-frames-20261015/poc/native-image.c:6:52: warning: no previous prototype for function 'abi_result' [-Wmissing-prototypes]
- `p-native-owned-frames-20261015/targets-retry.log.gz`: 6 | __attribute__((__used__,__noinline__)) struct pair abi_result(struct pair p,word key) {
- `p-native-owned-frames-20261015/owned-frames-before/1.txt.gz`: /bpf-1.o PASS rc=-13 stage=load executed=false
- `p-native-owned-frames-20261015/owned-frames-before/3.json.gz`: pass=true
- `p-native-owned-frames-20261015/owned-frames-before/2.json.gz`: pass=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 183 regular files and read 145 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-native-owned-frames-20261015/generator-final-check.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-native-owned-frames-20261015/registration-conflict-before.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-native-owned-frames-20261015/generator-final-controls.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-native-owned-frames-20261015/registrar-controls.json.gz: JSON parsing failed; preserved diagnostic lines only

CSV extracts: [p-native-owned-frames-20261015.001.csv](p-native-owned-frames-20261015.001.csv).
