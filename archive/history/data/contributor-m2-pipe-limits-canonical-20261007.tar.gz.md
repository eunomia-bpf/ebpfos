# contributor-m2-pipe-limits-canonical-20261007.tar.gz

Recorded 2026-10-10 from `results/omp-m2-pipe-limits-canonical-20261007.tar.gz`. Run date 2026-10-07 (name); lane contributor; stored allocation 2,494,464 bytes.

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

- `omp-m2-pipe-limits-canonical-20261007/canonical.json`: count=1012
- `omp-m2-pipe-limits-canonical-20261007/stock-verifier.log`: processed 340 insns (limit 1000000) max_states_per_insn 1 total_states 17 peak_states 17 mark_read 0

The extract contains 72 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 9 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [contributor-m2-pipe-limits-canonical-20261007.tar.gz.001.csv](omp-m2-pipe-limits-canonical-20261007.tar.gz.001.csv).
