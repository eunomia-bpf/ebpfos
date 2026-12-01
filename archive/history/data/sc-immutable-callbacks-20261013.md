# sc-immutable-callbacks-20261013

Recorded 2026-10-10 from `results/sc-immutable-callbacks-20261013`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/IMMUTABLE-CALLBACKS-20261013.md](../../archive/experiments/sc-static-calls/IMMUTABLE-CALLBACKS-20261013.md):

> No kernel, native entry, KOperation, verifier-budget change or full run.
> Raw: `results/sc-immutable-callbacks-20261013/`, retaining both successful
> arms and failed host setup attempts. Execution image `11d33b167c3e`;
> canonical stock admission also passes. Key data
> and all paired observations.

Recorded command/input/tool observations:

- `sc-immutable-callbacks-20261013/before-final/clang-version.log`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `sc-immutable-callbacks-20261013/before-final/clang++-version.log`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `sc-immutable-callbacks-20261013/before-final/clang-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `sc-immutable-callbacks-20261013/before/caller-context.log.gz`: LLVM ERROR: Could not load library '/workspaces/repository/.build/sc-five-register-dispatch-20261013/final-control-build/subprograms.so': /workspaces/repository/.build/sc-five-register-dispatch-20261013/final-control-build/subprograms.so: cannot open shared object file: No such file or directory
- `sc-immutable-callbacks-20261013/before/caller-context.log`: LLVM ERROR: Could not load library '/workspaces/repository/.build/sc-five-register-dispatch-20261013/final-control-build/subprograms.so': /workspaces/repository/.build/sc-five-register-dispatch-20261013/final-control-build/subprograms.so: cannot open shared object file: No such file or directory
- `sc-immutable-callbacks-20261013/evidence-readback.json.gz`: controls[0].pass=true
- `sc-immutable-callbacks-20261013/evidence-readback.json.gz`: controls[1].pass=true
- `sc-immutable-callbacks-20261013/evidence-readback.json.gz`: controls[2].pass=true
- `sc-immutable-callbacks-20261013/after-final/canonical-kvm.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 4056135 (timeout)
- `sc-immutable-callbacks-20261013/after-final/canonical-kvm.log`: qemu-system-x86_64: terminating on signal 15 from pid 4056135 (timeout)
- `sc-immutable-callbacks-20261013/after-final/canonical-verifier.log`: processed 503 insns (limit 1000000) max_states_per_insn 2 total_states 56 peak_states 56 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 355 regular files and read 142 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-immutable-callbacks-20261013.001.csv](sc-immutable-callbacks-20261013.001.csv).
