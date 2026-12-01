# proto-timekeeping-hres-20261013-02

Recorded 2026-10-10 from `results/proto-timekeeping-hres-20261013-02`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/timekeeping-hres-verified-steps/analysis.md](../../../experiments/proto/archive/loops/timekeeping-hres-verified-steps/analysis.md):

> The new timekeeping experiment's compressed raw is
> `results/proto-timekeeping-hres-20261013-02/`. It contains selected source,
> unchanged loop-split implementation, objects, complete named verifier logs,
> separate KVM commands/serial output and every compared read. The preflight
> folder retains the one-function canonical extraction. Attempt `-01/` fails
> on a mixed C++ `auto` declaration before any guest; `-02/` repairs it and
> completes both guests. Neither guest reports a warning or BUG. The measured
> source/objects remain unchanged after execution. The runner's inherited
> context field says native-set measurement pending; selection.json already
> records completed WK `025513Z`. Future orchestration fixes that description
> and runs the existing evidence readback automatically; no source rerun is
> needed for either report correction.

Recorded command/input/tool observations:

- `proto-timekeeping-hres-20261013-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-timekeeping-hres-20261013-02/ir-16.log.gz`: !38 = distinct !DICompileUnit(language: DW_LANG_C11, file: !39, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !40, retainedTypes: !181, globals: !3956, splitDebugInlining: false, nameTableKind: None)
- `proto-timekeeping-hres-20261013-02/ir-16.log.gz`: !3962 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3963, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3964, retainedTypes: !4229, globals: !7620, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-timekeeping-hres-20261013-02/ir-16.log.gz`: !3237 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3230, file: !54, line: 100, baseType: !3238, size: 64, offset: 128)
- `proto-timekeeping-hres-20261013-02/ir-16.log.gz`: !4119 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-timekeeping-hres-20261013-02/landed-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/proto-timekeeping-hres-20261013-02/work/assembly.so", "-passes=p-x86-lower,verify", "/workspaces/repository/results/proto-timekeeping-hres-20261013-02/work/source.bc", "-o", "/workspaces/repository/results/proto-timekeeping-hres-20261013-02/work/lowered.bc"], "rc": 0}
- `proto-timekeeping-hres-20261013-02/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-timekeeping-hres-20261013-02/work/sources/timekeeping-hres-verified-steps/control.cpp", "/workspaces/repository/results/proto-timekeeping-hres-20261013-02/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-timekeeping-hres-20261013-02/work/control"], "rc": 0}
- `proto-timekeeping-hres-20261013-02/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-timekeeping-hres-20261013-02/readback/handoff.csv.gz`: numeric.max_load_median_ns.count=24
- `proto-timekeeping-hres-20261013-02/readback/readback.json.gz`: already_admitted_hrtimer_bases_first=true
- `proto-timekeeping-hres-20261013-02/readback/readback.json.gz`: wk_clusters.verifier_limit: processed # insns (limit #) max_states_per_insn # total_states # peak_states # mark_read #=6

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 86 regular files and read 55 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-timekeeping-hres-20261013-02/compiled/permanent-odd.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-timekeeping-hres-20261013-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-timekeeping-hres-20261013-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-timekeeping-hres-20261013-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-timekeeping-hres-20261013-02.001.csv](proto-timekeeping-hres-20261013-02.001.csv).
