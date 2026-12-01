# m2-wait-callers-20261007.tar.gz

Recorded 2026-10-10 from `results/m2-wait-callers-20261007.tar.gz`. Run date 2026-10-07 (name); workstream M2; stored allocation 147,456 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Reproduction:
>
> ```sh
> python3 -m unittest discover -s experiments/m2-busybox-set -p test_wait_liveness.py -v
> python3 experiments/m2-busybox-set/wait_callers.py \
>   --out results/m2-wait-callers-20261007
> ```
>
> Raw: `results/m2-wait-callers-20261007.tar.gz`, including all local values, witness paths, selected names and analysis logs. Every archive payload is read back and hash-checked before expanded own output is removed. Python only orchestrates LLVM and reads JSON; no source/IR text parsing or product generation.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-wait-callers-20261007/direct-tests.log`: test_summary_counts_occurrences_not_unique_values (test_wait_liveness.LivenessTests.test_summary_counts_occurrences_not_unique_values) ... FAIL
- `m2-wait-callers-20261007/direct-tests.log`: FAIL: test_summary_counts_occurrences_not_unique_values (test_wait_liveness.LivenessTests.test_summary_counts_occurrences_not_unique_values)
- `m2-wait-callers-20261007/WAIT-CALLERS.md`: The read-only C++ LLVM18 pass `ebpfos-wait-caller-liveness` computes reverse direct-call reachability from the original sixteen scheduling API names, including aliases/casts and compiler suffixes. A breadth-first witness ends at the first API encountered; recursive cycles with a path to an API are retained with a finite witness. Cycles without a known path add no invented scheduling call. It does not traverse callback tables, indirect calls, assembly transfers or missing bodies.
- `m2-wait-callers-20261007/WAIT-CALLERS.md`: Caller selection is the published pipe entries and ramfs/tmpfs/tty file-operation entries, plus the twenty switching-related source roots and four wait helpers. The larger construction/lifecycle entry sets are not fully scanned here. Each selected caller is scanned at every direct call whose callee has a known API path. Scheduling in error, allocation, logging or otherwise infeasible source paths is included; this syntactic overapproximation establishes neither actual suspension nor sleep permission.
- `m2-wait-callers-20261007/WAIT-CALLERS.md`: The existing edge-aware backwards SSA fixed point records values used after each call; the future call result and current arguments stay separate. Dominating allocas are observations, not live memory or escape proofs. Opaque pointers and partial debug labels supply no object identity, bounds or relocation authority. Unknown targets can hide more waits; absence from this inventory cannot certify a caller nonblocking or safe to retire. No code/lowering, restart ABI, migration, admission or compiled drain/runtime is generated.
- `m2-wait-callers-20261007/tests.log`: test_result_is_not_available_before_wait (test_wait_liveness.LivenessTests.test_result_is_not_available_before_wait) ... ok
- `m2-wait-callers-20261007.tar.gz:artifact-counts`: regular_files=32
- `m2-wait-callers-20261007.tar.gz:artifact-counts`: member_bytes=1944012

The extract contains 48,201 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 32 regular files and read 26 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-wait-callers-20261007.tar.gz.001.csv](m2-wait-callers-20261007.tar.gz.001.csv), [m2-wait-callers-20261007.tar.gz.002.csv](m2-wait-callers-20261007.tar.gz.002.csv), [m2-wait-callers-20261007.tar.gz.003.csv](m2-wait-callers-20261007.tar.gz.003.csv), [m2-wait-callers-20261007.tar.gz.004.csv](m2-wait-callers-20261007.tar.gz.004.csv), [m2-wait-callers-20261007.tar.gz.005.csv](m2-wait-callers-20261007.tar.gz.005.csv), [m2-wait-callers-20261007.tar.gz.006.csv](m2-wait-callers-20261007.tar.gz.006.csv).
