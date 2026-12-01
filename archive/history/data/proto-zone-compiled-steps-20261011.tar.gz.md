# proto-zone-compiled-steps-20261011.tar.gz

Recorded 2026-10-10 from `results/proto-zone-compiled-steps-20261011.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/zone-compiled-steps/README.md](../../../experiments/proto/archive/loops/zone-compiled-steps/README.md):

> Analysis and 19 adjacent CSVs cite
> `results/proto-zone-compiled-steps-20261011/`, including failed loads and both
> native runs. CSV extracts together are below 1 MB; compressed raw is retained. No whole-image
> batch, canonical IR/BTF/image copy or timing-methodology study.

Recorded command/input/tool observations:

- `proto-zone-compiled-steps-20261011/attempt-2/3-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-zone-compiled-steps-20261011/attempt-2/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-zone-compiled-steps-20261011/attempt-2/input-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-zone-compiled-steps-20261011/extract-initial.log.gz`: TypeError: dict() got multiple values for keyword argument 'stage'
- `proto-zone-compiled-steps-20261011/attempt-2/input-ir.log.gz`: !1418 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !1180, file: !1123, line: 100, baseType: !1419, size: 64, offset: 128)
- `proto-zone-compiled-steps-20261011/commit.log.gz`: [main f818197ad] proto: compile zone watermark loops into verified steps
- `proto-zone-compiled-steps-20261011/commit.log.gz`: create mode 100644 experiments/proto/archive/loops/zone-compiled-steps/summary.csv
- `proto-zone-compiled-steps-20261011/extract-initial.log.gz`: admissions.append(dict(stage=stage,object=i,quantum=[0,1,4,16][i],log_level=4 if i==0 else 2,**record,processed=processed,max_states_per_insn=maximum,total_states=total,peak_states=peak,mark_read=mark,verdict=verdict,message=message,raw=(p/f'loads/{i}.verifier.gz').as_posix()))
- `proto-zone-compiled-steps-20261011/attempt-1/native/0.csv.gz`: numeric.calls.count=45864
- `proto-zone-compiled-steps-20261011/attempt-1/original-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-zone-compiled-steps-20261011/attempt-1/original-serial.log.gz`: PROTO_RESULTS_END

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 221 regular files and read 136 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-zone-compiled-steps-20261011/publication-files.json.gz: scalar experiments/proto/archive/loops/zone-compiled-steps/samples-1.csv too large for a key-data record
- proto-zone-compiled-steps-20261011/publication-files.json.gz: scalar experiments/proto/archive/loops/zone-compiled-steps/samples-4.csv too large for a key-data record
- proto-zone-compiled-steps-20261011/publication-files.json.gz: scalar experiments/proto/archive/loops/zone-compiled-steps/matrix.csv too large for a key-data record
- proto-zone-compiled-steps-20261011/publication-files.json.gz: scalar experiments/proto/archive/loops/zone-compiled-steps/samples-16.csv too large for a key-data record
- proto-zone-compiled-steps-20261011/publication-files.json.gz: scalar docs/lessons/loaded-pointer-is-scalar.md too large for a key-data record
- proto-zone-compiled-steps-20261011/attempt-2/2-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-zone-compiled-steps-20261011/attempt-2/0-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-zone-compiled-steps-20261011/attempt-2/3-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

15 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-zone-compiled-steps-20261011.tar.gz.001.csv](proto-zone-compiled-steps-20261011.tar.gz.001.csv).
