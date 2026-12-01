# proto-strnchr-tail-duplication-20261014-01.tar.gz

Recorded 2026-10-10 from `results/proto-strnchr-tail-duplication-20261014-01.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/strnchr-resume-tail-duplication/analysis.md](../../../experiments/proto/archive/loops/strnchr-resume-tail-duplication/analysis.md):

> `results/proto-strnchr-tail-duplication-20261014-preflight/` contains the first
> successful source reduction, all transformations and native/BPF emission,
> without KVM. `results/proto-strnchr-tail-duplication-20261014-01/` contains the
> frozen C++/C/Python inputs, generic-cut dependency, selected source IR,
> objects, commands, separate native/BPF KVM serial/results, native read
> oracle, raw checker logs and every returned record. The first KVM pair and
> first report pass. The final report source/log are retained compressed.
> Both preparations emit identical executable sections; original/shared-tail
> and native sections also match the preceding published control. Raw
> `.gz.gz` payloads require two decompressions.

Recorded command/input/tool observations:

- `proto-strnchr-tail-duplication-20261014-01/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-strnchr-tail-duplication-20261014-01/ir-1.log.gz`: !35 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-strnchr-tail-duplication-20261014-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-strnchr-tail-duplication-20261014-01/priority-context.txt.gz`: Scoped open boundary BusyBox: **78/1,012 (7.71%) with closure**; compiled 704, own-body 93; failures by owner: V 499; SC 224; P 158; U 38. 80% gap 732; image `51a53f1c3344`. [Analysis/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T200028Z-result/analysis.md). Whole-image boundary unchanged; replacement execution untested. Scoped cohort delta: compiled 778→704 (0 gained/74 lost, net -74); own_body_admitted 93→93 (0 gained/0 lost, net +0); closure_complete 78→78 (0 gained/0 lost, net +0); differing inputs, no isolated attribution. Path blockers (overlapping): `do_no_restart_syscall` 417 (not_checked); `__ebpfos_native
- `proto-strnchr-tail-duplication-20261014-01/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-strnchr-tail-duplication-20261014-01/priority-context.txt.gz`: Active BusyBox `20261014T221552Z`: compiler `4bdeb2c4f`, image `351475e5dc93`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T221552Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged. Next scoped check: [latest committed compiler/image](../../docs/history/wk-runs/wk-busybox-queue-consolidation-20261014.md), after this run's audited push/retirement; 22 unstarted intermediate checks superseded. Combined delta pending.
- `proto-strnchr-tail-duplication-20261014-01/priority-context.txt.gz`: BusyBox worklist (`184705Z`): union **8,639 bodies +258 open targets**, 845 admitted; 7,775 missing (joint callees 5,913/SC 1,031/V 596/U 198/P 37), plus 19 native bodies. Recorded-graph 80% minimum: **7,227 repairs +248 bindings**. [Complete worklist/greedy analysis](../../docs/history/wk-runs/wk-20261013T184705Z-busybox-worklist/analysis.md).
- `proto-strnchr-tail-duplication-20261014-01/ir-2.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-strnchr-tail-duplication-20261014-01/ir-2.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-strnchr-tail-duplication-20261014-01/ir-2.log.gz`: !48 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 81 regular files and read 50 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-strnchr-tail-duplication-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-strnchr-tail-duplication-20261014-01.tar.gz.001.csv](proto-strnchr-tail-duplication-20261014-01.tar.gz.001.csv).
