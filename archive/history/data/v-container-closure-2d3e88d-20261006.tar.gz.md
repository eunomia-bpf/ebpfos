# v-container-closure-2d3e88d-20261006.tar.gz

Recorded 2026-10-10 from `results/v-container-closure-2d3e88d-20261006.tar.gz`. Run date 2026-10-06 (name); workstream V; stored allocation 937,984 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> The abandoned substitution experiment is compressed separately in
> `results/v-container-closure-2d3e88d-20261006.tar.gz` (SHA256
> `70fa3db7b6c7be7e1ccd771675006c6c46aec05fd7e2e94e1a2adf914c84d879`).
> Its results do not count as closure evidence.

Recorded command/input/tool observations:

- `v-container-closure-2d3e88d-20261006/control-load/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56754d4f54-nzt58) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Tue Oct  6 22:51:36 UTC 2026
- `v-container-closure-2d3e88d-20261006/control-load/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56754d4f54-nzt58) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Tue Oct  6 22:51:36 UTC 2026
- `v-container-closure-2d3e88d-20261006/typed-composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56754d4f54-nzt58) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Tue Oct  6 22:51:36 UTC 2026

Observed results (source statements, including failed attempts):

- `v-container-closure-2d3e88d-20261006/control-load/guest.log`: libbpf: prog 'ebpfos_program': BPF program load failed: -EACCES
- `v-container-closure-2d3e88d-20261006/control-load/guest.log`: libbpf: prog 'ebpfos_program': failed to load: -EACCES
- `v-container-closure-2d3e88d-20261006/abandoned-phase.json`: status=historical diagnostics only; substitution route abandoned
- `v-container-closure-2d3e88d-20261006/build-and-run-driver.log`: "note": "Exact admitted objects, native bindings emitted by LLVM.",
- `v-container-closure-2d3e88d-20261006/cohort.tsv`: rows=2
- `v-container-closure-2d3e88d-20261006/typed-load/stock-loads.tsv`: counts.diagnostic_kind.verifier=2
- `v-container-closure-2d3e88d-20261006/typed-load/stock-loads.tsv`: outcomes[0].failure=
- `v-container-closure-2d3e88d-20261006/typed-load/stock-loads.tsv`: outcomes[1].failure=scalar_dereference

The extract contains 1,272 observation/field/table rows from 44 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 261 regular files and read 158 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-container-closure-2d3e88d-20261006.tar.gz.001.csv](v-container-closure-2d3e88d-20261006.tar.gz.001.csv).
