# p-loop-live-20261006.tar.gz

Recorded 2026-10-10 from `results/p-loop-live-20261006.tar.gz`. Run date 2026-10-06 (name); lane P; stored allocation 183,549,952 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-rounds.md](../../../docs/history/2026-10-10-p-planner-rounds.md):

> Raw evidence: `results/p-loop-live-20261006.tar.gz`. Source pin for this pair is
> 981 functions / 9ac; the current M2 992 / c850 pin awaits R integration.
> No product Python generators, source/IR regular expressions, custom verifier,
> verifier-limit changes, kernel builds or bytecode repairs are used in this step.

Recorded command/input/tool observations:

- `p-loop-live-20261006/candidate-stock/guest-wire.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Mon Oct  5 20:56:13 UTC 2026
- `p-loop-live-20261006/candidate-stock/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Mon Oct  5 20:56:13 UTC 2026
- `p-loop-live-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Mon Oct  5 20:56:13 UTC 2026

Observed results (source statements, including failed attempts):

- `p-loop-live-20261006/6343-codegen.log`: llc: error: No such file or directory
- `p-loop-live-20261006/before-build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `p-loop-live-20261006/alias-fix/compiler-config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,ebpfos-module-asm-return,verify
- `p-loop-live-20261006/alias-fix/compiler-config.json`: pre_entry_steps[0].passes=ebpfos-btf-types,verify
- `p-loop-live-20261006/paired-control-stock/stock-loads.tsv`: outcomes[753].failure=other_verifier_or_interleaved
- `p-loop-live-20261006/paired-control-stock/stock-loads.tsv`: outcomes[754].failure=other_verifier_or_interleaved
- `p-loop-live-20261006/paired-guests-driver.log`: GUEST_COMPLETE control composed {'cohort': 981, 'built': 755, 'accepted': 23, 'load_attempted': 23, 'loaded': 23, 'bound': 23, 'running': 20, 'exercised': 20, 'compiled_calls': 2066, 'fallbacks': 0, 'typed_lease_present': True, 'native_control_equal': True, 'component': True, 'note': 'Exact admitted objects, native bindings emitted by LLVM.', 'workload_ok': True, 'clusters': [{'stage': 'load', 'failure': 'native_kfunc_permission', 'functions': 246}, {'stage': 'load', 'failure': 'instruction_at_verifier_log_end', 'functions': 117}, {'stage': 'load', 'failure': 'typed_container_offset', 'functions': 116}, {'stage': 'load', 'failure':

The extract contains 370,300 observation/field/table rows from 5270 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 95,835 regular files and read 50,556 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- p-loop-live-20261006/before-native-identities.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-loop-live-20261006/candidates.tsv: 2 rows disagree with the table header
- p-loop-live-20261006/candidates.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-loop-live-20261006/compiler-snapshot/native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-loop-live-20261006/context-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-loop-live-20261006/full-control/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-loop-live-20261006/full-control/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-loop-live-20261006.tar.gz.001.csv](p-loop-live-20261006.tar.gz.001.csv), [p-loop-live-20261006.tar.gz.002.csv](p-loop-live-20261006.tar.gz.002.csv), [p-loop-live-20261006.tar.gz.003.csv](p-loop-live-20261006.tar.gz.003.csv), [p-loop-live-20261006.tar.gz.004.csv](p-loop-live-20261006.tar.gz.004.csv), [p-loop-live-20261006.tar.gz.005.csv](p-loop-live-20261006.tar.gz.005.csv), [p-loop-live-20261006.tar.gz.006.csv](p-loop-live-20261006.tar.gz.006.csv), [p-loop-live-20261006.tar.gz.007.csv](p-loop-live-20261006.tar.gz.007.csv), [p-loop-live-20261006.tar.gz.008.csv](p-loop-live-20261006.tar.gz.008.csv), [p-loop-live-20261006.tar.gz.009.csv](p-loop-live-20261006.tar.gz.009.csv), [p-loop-live-20261006.tar.gz.010.csv](p-loop-live-20261006.tar.gz.010.csv), [p-loop-live-20261006.tar.gz.011.csv](p-loop-live-20261006.tar.gz.011.csv), [p-loop-live-20261006.tar.gz.012.csv](p-loop-live-20261006.tar.gz.012.csv), [p-loop-live-20261006.tar.gz.013.csv](p-loop-live-20261006.tar.gz.013.csv), [p-loop-live-20261006.tar.gz.014.csv](p-loop-live-20261006.tar.gz.014.csv), [p-loop-live-20261006.tar.gz.015.csv](p-loop-live-20261006.tar.gz.015.csv), [p-loop-live-20261006.tar.gz.016.csv](p-loop-live-20261006.tar.gz.016.csv), [p-loop-live-20261006.tar.gz.017.csv](p-loop-live-20261006.tar.gz.017.csv), [p-loop-live-20261006.tar.gz.018.csv](p-loop-live-20261006.tar.gz.018.csv), [p-loop-live-20261006.tar.gz.019.csv](p-loop-live-20261006.tar.gz.019.csv), [p-loop-live-20261006.tar.gz.020.csv](p-loop-live-20261006.tar.gz.020.csv), [p-loop-live-20261006.tar.gz.021.csv](p-loop-live-20261006.tar.gz.021.csv), [p-loop-live-20261006.tar.gz.022.csv](p-loop-live-20261006.tar.gz.022.csv), [p-loop-live-20261006.tar.gz.023.csv](p-loop-live-20261006.tar.gz.023.csv), [p-loop-live-20261006.tar.gz.024.csv](p-loop-live-20261006.tar.gz.024.csv), [p-loop-live-20261006.tar.gz.025.csv](p-loop-live-20261006.tar.gz.025.csv), [p-loop-live-20261006.tar.gz.026.csv](p-loop-live-20261006.tar.gz.026.csv), [p-loop-live-20261006.tar.gz.027.csv](p-loop-live-20261006.tar.gz.027.csv), [p-loop-live-20261006.tar.gz.028.csv](p-loop-live-20261006.tar.gz.028.csv), [p-loop-live-20261006.tar.gz.029.csv](p-loop-live-20261006.tar.gz.029.csv), [p-loop-live-20261006.tar.gz.030.csv](p-loop-live-20261006.tar.gz.030.csv), [p-loop-live-20261006.tar.gz.031.csv](p-loop-live-20261006.tar.gz.031.csv), [p-loop-live-20261006.tar.gz.032.csv](p-loop-live-20261006.tar.gz.032.csv), [p-loop-live-20261006.tar.gz.033.csv](p-loop-live-20261006.tar.gz.033.csv), [p-loop-live-20261006.tar.gz.034.csv](p-loop-live-20261006.tar.gz.034.csv), [p-loop-live-20261006.tar.gz.035.csv](p-loop-live-20261006.tar.gz.035.csv), [p-loop-live-20261006.tar.gz.036.csv](p-loop-live-20261006.tar.gz.036.csv), [p-loop-live-20261006.tar.gz.037.csv](p-loop-live-20261006.tar.gz.037.csv), [p-loop-live-20261006.tar.gz.038.csv](p-loop-live-20261006.tar.gz.038.csv), [p-loop-live-20261006.tar.gz.039.csv](p-loop-live-20261006.tar.gz.039.csv), [p-loop-live-20261006.tar.gz.040.csv](p-loop-live-20261006.tar.gz.040.csv), [p-loop-live-20261006.tar.gz.041.csv](p-loop-live-20261006.tar.gz.041.csv), [p-loop-live-20261006.tar.gz.042.csv](p-loop-live-20261006.tar.gz.042.csv), [p-loop-live-20261006.tar.gz.043.csv](p-loop-live-20261006.tar.gz.043.csv), [p-loop-live-20261006.tar.gz.044.csv](p-loop-live-20261006.tar.gz.044.csv), [p-loop-live-20261006.tar.gz.045.csv](p-loop-live-20261006.tar.gz.045.csv), [p-loop-live-20261006.tar.gz.046.csv](p-loop-live-20261006.tar.gz.046.csv), [p-loop-live-20261006.tar.gz.047.csv](p-loop-live-20261006.tar.gz.047.csv), [p-loop-live-20261006.tar.gz.048.csv](p-loop-live-20261006.tar.gz.048.csv).
