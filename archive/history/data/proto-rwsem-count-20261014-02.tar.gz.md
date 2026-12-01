# proto-rwsem-count-20261014-02.tar.gz

Recorded 2026-10-10 from `results/proto-rwsem-count-20261014-02.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/rwsem-count-acquisition-steps/README.md](../../../experiments/proto/archive/native-abi/rwsem-count-acquisition-steps/README.md):

> ```sh
> python3 experiments/proto/archive/native-abi/rwsem-count-acquisition-steps/run.py --out results/<fresh>
> python3 experiments/proto/archive/native-abi/rwsem-count-acquisition-steps/extract.py --raw results/<fresh>
> # Historical cleanup comparison:
> python3 experiments/proto/archive/native-abi/rwsem-count-acquisition-steps/compare.py --before results/proto-rwsem-count-20261014-02 --after results/proto-rwsem-count-20261014-03
> ```

Recorded command/input/tool observations:

- `proto-rwsem-count-20261014-02/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-rwsem-count-20261014-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-rwsem-count-20261014-02/ir-16.log.gz`: !34 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-rwsem-count-20261014-02/control-build.log.gz`: /usr/bin/ld: final link failed: bad value
- `proto-rwsem-count-20261014-02/control-build.log.gz`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)
- `proto-rwsem-count-20261014-02/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-rwsem-count-20261014-02/failure.log.gz`: RuntimeError: control-build: /usr/bin/ld: /workspaces/repository/results/proto-rwsem-count-20261014-02/work/native.o:(.data+0x1028): undefined reference to `init_top_pgt'
- `proto-rwsem-count-20261014-02/failure.log.gz`: /usr/bin/ld: final link failed: bad value
- `proto-rwsem-count-20261014-02/failure.log.gz`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 51 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-rwsem-count-20261014-02.tar.gz.001.csv](proto-rwsem-count-20261014-02.tar.gz.001.csv).
