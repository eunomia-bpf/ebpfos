# v-btf-context-20261005.tar.xz

Recorded 2026-10-10 from `results/v-btf-context-20261005.tar.xz`. Run date 2026-10-05 (name); workstream V; stored allocation 3,698,688 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: `results/v-btf-d93-context-20261005.tar.xz`, containing source units,
> compiler snapshots/plugins, object arms, source/hash and byte comparisons,
> all four guest wire logs and complete verdicts. Original source units reuse
> `results/v-btf-parameter-20261005.tar.xz`; the exact original prior objects
> reuse `results/v-btf-context-20261005.tar.xz`. Expanded evidence and owned
> build intermediates are deleted after archive integrity/artifact checks.
> The paired native-output control has zero bindings and demonstrates no
> composed execution. V composed gain is zero.

Recorded command/input/tool observations:

- `results/v-btf-context-20261005/candidate/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `results/v-btf-context-20261005/candidate/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `results/v-btf-context-20261005/control/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `results/v-btf-context-20261005/pipeline-tests.log`: ERROR: test_duplicate_native_record_names_keep_exact_context_identity (__main__.PublishTest.test_duplicate_native_record_names_keep_exact_context_identity) (variant='same')
- `results/v-btf-context-20261005/pipeline-tests.log`: subprocess.CalledProcessError: Command '['llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', '/tmp/route-publish-7ygdeo6t/node_value.bc', '-o', '/tmp/route-publish-7ygdeo6t/same.o']' returned non-zero exit status 1.
- `results/v-btf-context-20261005/evidence-check.json`: control_matches_recorded_verdicts=true
- `results/v-btf-context-20261005/artifact-sha256.json`: candidate-source/btf_type_pass.cpp=36d7a523b4a58cbc0b3f722926f973f25416b71ddbb2c79017b3319d02de6121
- `results/v-btf-context-20261005/comparison.tsv`: rows=73
- `results/v-btf-context-20261005/control/build.tsv`: outcomes[70].reason=
- `results/v-btf-context-20261005/control/build.tsv`: outcomes[71].reason=
- `results/v-btf-context-20261005/control/build.tsv`: outcomes[72].reason=

The extract contains 17,330 observation/field/table rows from 331 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,667 regular files and read 2,415 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-btf-context-20261005.tar.xz.001.csv](v-btf-context-20261005.tar.xz.001.csv), [v-btf-context-20261005.tar.xz.002.csv](v-btf-context-20261005.tar.xz.002.csv).
