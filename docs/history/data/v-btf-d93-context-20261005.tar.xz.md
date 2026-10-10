# v-btf-d93-context-20261005.tar.xz

Recorded 2026-10-10 from `results/v-btf-d93-context-20261005.tar.xz`. Run date 2026-10-05 (name); lane V; stored allocation 59,793,408 bytes.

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

- `results/v-btf-d93-context-20261005/old-build/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `results/v-btf-d93-context-20261005/old-build/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `results/v-btf-d93-context-20261005/candidate/13011-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/v-btf-d93-context/candidate/functions/13011/10.bc -o /workspaces/repository/.build/v-btf-d93-context/candidate/objects/13011.o

Observed results (source statements, including failed attempts):

- `results/v-btf-d93-context-20261005/replay/outcomes.tsv`: counts.first_failure_stage.=9
- `results/v-btf-d93-context-20261005/replay/outcomes.tsv`: counts.first_failure.=9
- `results/v-btf-d93-context-20261005/replay/koperation-data/opcode-manifest.tsv`: rows=21
- `results/v-btf-d93-context-20261005/replay/koperation-data/intrinsic-opcodes.tsv`: rows=4660
- `results/v-btf-d93-context-20261005/replay/koperation-data/intrinsic-opcodes.tsv`: counts.mc_opcode.MOV64rr=4660
- `results/v-btf-d93-context-20261005/entry-tests.log`: run('opt','-load-pass-plugin='+str(self.plugins/'route_globals.so'),
- `results/v-btf-d93-context-20261005/entry-tests.log`: subprocess.CalledProcessError: Command '['opt', '-load-pass-plugin=/workspaces/repository/results/v-btf-d93-context-20261005/new-source/route_globals.so', '-load-pass-plugin=/workspaces/repository/results/v-btf-d93-context-20261005/new-source/route_publish.so', '-passes=ebpfos-native-globals,internalize,globaldce,ebpfos-route-finalize-maps,verify', '-internalize-public-api-list=ebpfos_program,ebpfos_entry_license', '/tmp/route-publish-zrfq7uca/borrowed.bc', '-o', '/tmp/route-publish-zrfq7uca/borrowed.bc']' returned non-zero exit status 1.
- `results/v-btf-d93-context-20261005/entry-tests.log`: FAILED (errors=1)

The extract contains 62,930 observation/field/table rows from 905 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 14,869 regular files and read 7,553 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- results/v-btf-d93-context-20261005/replay/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- results/v-btf-d93-context-20261005/replay/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- results/v-btf-d93-context-20261005/compiler/native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- results/v-btf-d93-context-20261005/candidate/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- results/v-btf-d93-context-20261005/candidate/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- results/v-btf-d93-context-20261005/control/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- results/v-btf-d93-context-20261005/control/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-btf-d93-context-20261005.tar.xz.001.csv](v-btf-d93-context-20261005.tar.xz.001.csv), [v-btf-d93-context-20261005.tar.xz.002.csv](v-btf-d93-context-20261005.tar.xz.002.csv), [v-btf-d93-context-20261005.tar.xz.003.csv](v-btf-d93-context-20261005.tar.xz.003.csv), [v-btf-d93-context-20261005.tar.xz.004.csv](v-btf-d93-context-20261005.tar.xz.004.csv), [v-btf-d93-context-20261005.tar.xz.005.csv](v-btf-d93-context-20261005.tar.xz.005.csv), [v-btf-d93-context-20261005.tar.xz.006.csv](v-btf-d93-context-20261005.tar.xz.006.csv), [v-btf-d93-context-20261005.tar.xz.007.csv](v-btf-d93-context-20261005.tar.xz.007.csv), [v-btf-d93-context-20261005.tar.xz.008.csv](v-btf-d93-context-20261005.tar.xz.008.csv), [v-btf-d93-context-20261005.tar.xz.009.csv](v-btf-d93-context-20261005.tar.xz.009.csv).
