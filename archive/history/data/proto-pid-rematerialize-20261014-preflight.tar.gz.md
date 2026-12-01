# proto-pid-rematerialize-20261014-preflight.tar.gz

Recorded 2026-10-10 from `results/proto-pid-rematerialize-20261014-preflight.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/pid-lookup-rematerialized-indices/analysis.md](../../../experiments/proto/archive/native-abi/pid-lookup-rematerialized-indices/analysis.md):

> Raw roots, all compressed, are
> `results/proto-pid-rematerialize-20261014-preflight/`, `-preflight-02/`,
> `-01/` and `-preflight-03/`. The first preparation extracts only this leaf
> from canonical IR in place and emits every form. The second uses fixed
> insertion anchors instead of generated-name ordering, with identical emitted
> sections. The first KVM pair and source-state report pass in `-01/`.
> The final host preparation narrows eligibility to deterministic integer
> operations/casts and GEP; all actual operations qualify and every native,
> observed-native and BPF executable section matches the KVM inputs. Both
> successful report versions are retained; no failed guest or report is omitted.
> Final construction files are frozen in `-preflight-03/`; final report source
> and log are in `-01/`. Selected source IR, the existing assembly plugin,
> objects, exact commands, KVM serial/results, native oracle and all returned
> records remain compressed. Double `.gz.gz` payloads need two decompressions.

Recorded command/input/tool observations:

- `proto-pid-rematerialize-20261014-preflight/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-pid-rematerialize-20261014-preflight/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-pid-rematerialize-20261014-preflight/ir-1.log.gz`: !39 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-pid-rematerialize-20261014-preflight/landed-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/proto-pid-rematerialize-20261014-preflight/work/assembly.so", "-passes=p-x86-lower,verify", "/workspaces/repository/results/proto-pid-rematerialize-20261014-preflight/work/source.bc", "-o", "/workspaces/repository/results/proto-pid-rematerialize-20261014-preflight/work/lowered.bc"], "rc": 0}
- `proto-pid-rematerialize-20261014-preflight/ir-1.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-pid-rematerialize-20261014-preflight/ir-1.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-pid-rematerialize-20261014-preflight/ir-2.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-pid-rematerialize-20261014-preflight/ir-2.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-pid-rematerialize-20261014-preflight/ir-2.log.gz`: !52 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 53 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-pid-rematerialize-20261014-preflight.tar.gz.001.csv](proto-pid-rematerialize-20261014-preflight.tar.gz.001.csv).
