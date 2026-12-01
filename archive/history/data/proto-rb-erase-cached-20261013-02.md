# proto-rb-erase-cached-20261013-02

Recorded 2026-10-10 from `results/proto-rb-erase-cached-20261013-02`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/rb-erase-cached-verified-steps/analysis.md](../../../experiments/proto/archive/loops/rb-erase-cached-verified-steps/analysis.md):

> - `results/proto-rb-erase-cached-20261013-preflight/`: failed old-linker lookup,
>   current-linker extraction, canonical physical `void` definition and corrected
>   source preparation. The first pointer-result expectation refuses before
>   creating a leaf. Current header spelling cannot override the actual ABI.
> - `results/proto-rb-erase-cached-20261013-01/`: frozen initial sources and
>   missing-leaf setup failure; no KVM or verifier verdict.
> - `results/proto-rb-erase-cached-20261013-02/`: corrected void-native ABI,
>   frozen compiler/reader/controller, emitted IR/objects, image/compiler
>   identities, owned KVM commands, both serial outputs, three verifier logs,
>   full original/observed final inputs and every comparison. The original stays
>   void; the returning-step wrapper's zero completion cell is diagnostic only.

Recorded command/input/tool observations:

- `proto-rb-erase-cached-20261013-02/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-rb-erase-cached-20261013-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-rb-erase-cached-20261013-02/ir-16.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-rb-erase-cached-20261013-02/selection.json.gz`: per_function.failure_cause=loop_bound: infinite loop detected at insn #
- `proto-rb-erase-cached-20261013-02/selection.json.gz`: per_function.failure_owner=U
- `proto-rb-erase-cached-20261013-02/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-rb-erase-cached-20261013-02/work/sources/rb-erase-cached-verified-steps/control.cpp", "/workspaces/repository/results/proto-rb-erase-cached-20261013-02/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-rb-erase-cached-20261013-02/work/control"], "rc": 0}
- `proto-rb-erase-cached-20261013-02/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-rb-erase-cached-20261013-02/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-rb-erase-cached-20261013-02/compiled/16-verifier.log.gz`: processed 1451 insns (limit 1000000) max_states_per_insn 0 total_states 116 peak_states 116 mark_read 0
- `proto-rb-erase-cached-20261013-02/native/kernel.log.gz`: [    0.734643] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-rb-erase-cached-20261013-02/native/kernel.log.gz`: [    0.742556] busybox (71) used greatest stack depth: 13848 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 80 regular files and read 50 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-rb-erase-cached-20261013-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-rb-erase-cached-20261013-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-rb-erase-cached-20261013-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-rb-erase-cached-20261013-02.001.csv](proto-rb-erase-cached-20261013-02.001.csv).
