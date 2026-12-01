# v-runner-policy-20261006.tar.gz

Recorded 2026-10-10 from `results/v-runner-policy-20261006.tar.gz`. Run date 2026-10-06 (name); workstream V; stored allocation 1,187,840 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> `dc9953d6` removes the global KVM lock from the shared unified load runner.
> Guest memory is configurable through `--guest-memory` or
> `UNIFIED_GUEST_MEMORY`, without a maximum; the earlier 3 GiB default is
> restored. Syntax/CLI checks and a host-only replay with `--guest-memory 6144`
> preserve all **790 recorded verdicts / 22 accepted**, without a new guest.
> Raw replay diagnostics: `results/v-runner-policy-20261006.tar.gz`
> (SHA-256 `f587576f68e33700a4d7171d1e00340e5ad77a721e135706da97dbec32977043`;
> content readback and `gzip -t` pass; expanded diagnostics removed).
> The completed union run below retains the locks and resources actually used
> under the preceding instruction; it is historical execution evidence.
> **Latest KVM counts: 22 accepted, classes 60/45/663; 21 clean composed; new admissions 0.**

Recorded command/input/tool observations:

- `v-runner-policy-20261006/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `v-runner-policy-20261006/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026

Observed results (source statements, including failed attempts):

- `v-runner-policy-20261006/build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `v-runner-policy-20261006/build.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=28
- `v-runner-policy-20261006/build.tsv`: rows=1006
- `v-runner-policy-20261006/build.tsv`: counts.stage.built=790
- `v-runner-policy-20261006/build.tsv`: counts.stage.codegen=137
- `v-runner-policy-20261006/stock-loads.tsv`: outcomes[787].failure=scalar_dereference
- `v-runner-policy-20261006/stock-loads.tsv`: outcomes[788].failure=other_verifier_or_interleaved
- `v-runner-policy-20261006/stock-loads.tsv`: outcomes[789].failure=other_verifier_or_interleaved

The extract contains 8,213 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 9 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-runner-policy-20261006.tar.gz.001.csv](v-runner-policy-20261006.tar.gz.001.csv).
