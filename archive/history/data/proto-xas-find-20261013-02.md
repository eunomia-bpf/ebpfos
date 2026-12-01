# proto-xas-find-20261013-02

Recorded 2026-10-10 from `results/proto-xas-find-20261013-02`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/xas-find-verified-steps/analysis.md](../../../experiments/proto/archive/loops/xas-find-verified-steps/analysis.md):

> Compressed raw `results/proto-xas-find-20261013-02/` retains the selected
> canonical closure, unchanged generic split, native/BPF objects, complete named
> verifier logs and separate KVM commands/serial output. Preflight retains its
> single recursive source extraction. Canonical IR/BTF/image remain in place.
> The compiler and actual diagnostic image are identified in the README; this
> image differs from WK's L1 verifier. The corrected pair has no controller
> errors or kernel warnings.

Recorded command/input/tool observations:

- `proto-xas-find-20261013-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-xas-find-20261013-02/ir-16.log.gz`: !36 = distinct !DICompileUnit(language: DW_LANG_C11, file: !37, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !38, retainedTypes: !180, globals: !3957, splitDebugInlining: false, nameTableKind: None)
- `proto-xas-find-20261013-02/ir-16.log.gz`: !3963 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3964, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3965, retainedTypes: !4230, globals: !7621, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-xas-find-20261013-02/ir-16.log.gz`: !3240 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3233, file: !53, line: 100, baseType: !3241, size: 64, offset: 128)
- `proto-xas-find-20261013-02/ir-16.log.gz`: !4120 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-xas-find-20261013-02/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-xas-find-20261013-02/work/sources/xas-find-verified-steps/control.cpp", "/workspaces/repository/results/proto-xas-find-20261013-02/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-xas-find-20261013-02/work/control"], "rc": 0}
- `proto-xas-find-20261013-02/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-xas-find-20261013-02/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-xas-find-20261013-02/native/kernel.log.gz`: [    1.542410] kwatchdog (67) used greatest stack depth: 15176 bytes left
- `proto-xas-find-20261013-02/native/kernel.log.gz`: [    1.642874] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-xas-find-20261013-02/native/kernel.log.gz`: [    1.658486] busybox (68) used greatest stack depth: 13848 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 76 regular files and read 48 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-xas-find-20261013-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-xas-find-20261013-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-xas-find-20261013-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-xas-find-20261013-02.001.csv](proto-xas-find-20261013-02.001.csv).
