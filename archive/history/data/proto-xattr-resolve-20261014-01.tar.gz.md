# proto-xattr-resolve-20261014-01.tar.gz

Recorded 2026-10-10 from `results/proto-xattr-resolve-20261014-01.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/xattr-phase-functions/README.md](../../../experiments/proto/archive/native-abi/xattr-phase-functions/README.md):

> Raw: `results/proto-xattr-phases-20261014-preflight/` and
> `results/proto-xattr-phases-20261014-01/`, all compressed. The default source
> is the retained selected extraction from `results/proto-xattr-resolve-20261014-01/source.bc.gz`;
> `--source` accepts a path to that selected compressed module. This
> consumed input must remain available. No workstream build tree is created.

Recorded command/input/tool observations:

- `proto-xattr-resolve-20261014-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-xattr-resolve-20261014-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-xattr-resolve-20261014-01/ir-16.log.gz`: !35 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-xattr-resolve-20261014-01/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-xattr-resolve-20261014-01/compiled/control.log.gz`: libbpf: prog 'xattr_resolve_entry': BPF program load failed: -EINVAL
- `proto-xattr-resolve-20261014-01/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-xattr-resolve-20261014-01/work/sources/xattr-resolve-verified-steps/control.cpp", "/workspaces/repository/results/proto-xattr-resolve-20261014-01/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-xattr-resolve-20261014-01/work/control"], "rc": 0}
- `proto-xattr-resolve-20261014-01/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-xattr-resolve-20261014-01/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-xattr-resolve-20261014-01/native/kernel.log.gz`: [    1.632390] busybox (70) used greatest stack depth: 13848 bytes left
- `proto-xattr-resolve-20261014-01/native/kernel.log.gz`: [    1.645316] busybox (73) used greatest stack depth: 13808 bytes left
- `proto-xattr-resolve-20261014-01/native/kernel.log.gz`: [    1.682904] control (75) used greatest stack depth: 13352 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 85 regular files and read 54 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-xattr-resolve-20261014-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-xattr-resolve-20261014-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-xattr-resolve-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-xattr-resolve-20261014-01.tar.gz.001.csv](proto-xattr-resolve-20261014-01.tar.gz.001.csv).
