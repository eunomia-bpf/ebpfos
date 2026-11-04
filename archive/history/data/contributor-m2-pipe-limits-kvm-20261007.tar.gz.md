# contributor-m2-pipe-limits-kvm-20261007.tar.gz

Recorded 2026-10-10 from `results/omp-m2-pipe-limits-kvm-20261007.tar.gz`. Run date 2026-10-07 (name); lane contributor; stored allocation 25,440,256 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-contributor-differential-rounds.md](../../../docs/history/2026-10-10-omp-differential-rounds.md):

> - m2 pipe-limits: 2048 paired cases, 0 differences and 0 post-state
>   differences over 2048×40 words; `compiled 2, admitted 2, running 2`
>   (`results/omp-m2-pipe-limits-kvm-20261007`,
>   `results/omp-m2-pipe-limits-canonical-20261007`).
> - sc-static-calls: `run-closure.py` 1024 cases / 0 diffs; `run-ops.py` 7168
>   cases / 0 diffs (commit `22cae35e` dropped brittle compiler-generated
>   dispatcher-name assertions from `ops_runner.cpp`, keeping only the source
>   bodies that are the closure contract).

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `omp-m2-pipe-limits-kvm-20261007/source-closure.tsv`: rows=2
- `omp-m2-pipe-limits-kvm-20261007/source-closure.tsv`: counts.kind.definition=2
- `omp-m2-pipe-limits-kvm-20261007/final-closure.tsv`: rows=5
- `omp-m2-pipe-limits-kvm-20261007/stock-verifier.log`: processed 340 insns (limit 1000000) max_states_per_insn 1 total_states 17 peak_states 17 mark_read 0
- `omp-m2-pipe-limits-kvm-20261007/input-identities.json`: /workspaces/repository/experiments/v-verifier/closure_asm_pass.cpp=1a96bdb4b7b2916bae8721c0f3b8e3f0beee007e2c0032c52e2c021fa522b1ec
- `omp-m2-pipe-limits-kvm-20261007/input-identities.json`: /workspaces/repository/tools/componentizer/abi_debug_pass.cpp=230bf67a4164f2438c938a32121c77e4579475b850c8e2fee24816924010d390

The extract contains 336 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 42 regular files and read 25 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [contributor-m2-pipe-limits-kvm-20261007.tar.gz.001.csv](omp-m2-pipe-limits-kvm-20261007.tar.gz.001.csv).
