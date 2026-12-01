# proto-utf16-conversion-20261013-04

Recorded 2026-10-10 from `results/proto-utf16-conversion-20261013-04`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/unnamed-btf-function-parameters.md](../../../docs/lessons/unnamed-btf-function-parameters.md):

> The UTF16 conversion prototype
> adds an ordinary C outlined byte store to keep a checked relative index in its
> map address. Its debug cleanup preserved readers and writers but omitted the
> new `write_byte` function, stripping its existing C function description. In
> `results/proto-utf16-conversion-20261013-04/`, native passes; libbpf returns
> `-ENOENT` while relocating both objects with `missing .BTF.ext function info`.
> Verifier logs are empty and no BPF entry executes. Preserving that C helper's
> original description in `-05/` completes both loads and all 3,952 comparisons
> against separate native KVM. No BTF is dropped or fabricated, and source loop
> cuts/encoding remain unchanged. The attempts CSV
> keeps the relocation failure distinct from the preceding private-writer
> verifier refusals and the final named global checks.

Recorded command/input/tool observations:

- `proto-utf16-conversion-20261013-04/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-utf16-conversion-20261013-04/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-utf16-conversion-20261013-04/ir-16.log.gz`: !35 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-utf16-conversion-20261013-04/selection.json.gz`: per_function.own_body_verdict=rejected
- `proto-utf16-conversion-20261013-04/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-utf16-conversion-20261013-04/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-utf16-conversion-20261013-04/work/sources/utf16-conversion-verified-steps/control.cpp", "/workspaces/repository/results/proto-utf16-conversion-20261013-04/work/native.o", "/workspaces/repository/results/proto-utf16-conversion-20261013-04/work/traced.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-utf16-conversion-202610
- `proto-utf16-conversion-20261013-04/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-utf16-conversion-20261013-04/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-utf16-conversion-20261013-04/native/kernel.log.gz`: [    1.385580] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-utf16-conversion-20261013-04/native/kernel.log.gz`: [    1.398347] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-utf16-conversion-20261013-04/native/kernel.log.gz`: [    1.408226] busybox (71) used greatest stack depth: 13840 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 83 regular files and read 51 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-utf16-conversion-20261013-04/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-utf16-conversion-20261013-04/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-utf16-conversion-20261013-04.001.csv](proto-utf16-conversion-20261013-04.001.csv).
