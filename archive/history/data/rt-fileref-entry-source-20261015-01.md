# rt-fileref-entry-source-20261015-01

Recorded 2026-10-10 from `results/rt-fileref-entry-source-20261015-01`. Run date 2026-10-15 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/native-entry/pending-effects-analysis.md](../../archive/experiments/rt-component-runtime/native-entry/pending-effects-analysis.md):

> Selection still uses WK's completed open-boundary table at 20261014T221552Z.
> Five selected functions are compiled, own-body admitted and closure complete
> there, including the existing signal writer. Host preparation of four further
> candidates identifies actual interface limits before attempting execution:
> `sane_fdtable_size` has no FUNC in this execution image; `rw_verify_area` has
> an unbounded primitive position-pointer context; the current C++ write contract
> refuses the file-reference writer's existing atomic64 footprint and the timer
> updater's non-scalar writes. The position-pointer case is an interface/code
> inspection, not a submitted verifier rejection. None is loaded, executed or
> counted here. Earlier restored-tool and current-tool failures stay distinct in
> `results/rt-fileref-entry-source-20261015-01/`.
> Completed WK selection,
> preparation results.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-fileref-entry-source-20261015-01/timer-current-contract.log.gz`: LLVM ERROR: non-scalar write needs a separate contract
- `rt-fileref-entry-source-20261015-01/bound-lift-traceback.log.gz`: RuntimeError: source-bound-abi: LLVM ERROR: closure has an unlifted instruction
- `rt-fileref-entry-source-20261015-01/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-fileref-entry-source-20261015-01/initial-lift-traceback.log.gz`: RuntimeError: source-abi: LLVM ERROR: closure has an unlifted instruction
- `rt-fileref-entry-source-20261015-01/source-lift.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-fdtable-entry-20261015-01/tools/compiler/assembly.so", "-passes=p-x86-lower,verify", "/tmp/rt-fileref.bc", "-o", "/workspaces/repository/.build/rt-fdtable-entry-20261015-01/tools/lifted.bc"], "rc": 0}
- `rt-fileref-entry-source-20261015-01/file-ref-current-contract.log.gz`: LLVM ERROR: locked instruction has no exact scalar argument field: effect=0 argument=0 prototype=0 kind=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 23 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-fileref-entry-source-20261015-01.001.csv](rt-fileref-entry-source-20261015-01.001.csv).
