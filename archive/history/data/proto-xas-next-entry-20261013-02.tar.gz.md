# proto-xas-next-entry-20261013-02.tar.gz

Recorded 2026-10-10 from `results/proto-xas-next-entry-20261013-02.tar.gz`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/xas-next-entry-verified-steps/README.md](../../../experiments/proto/archive/loops/xas-next-entry-verified-steps/README.md):

> Compressed raw: `results/proto-xas-next-entry-20261013-preflight/`, `results/proto-xas-next-entry-20261013-01/`, `results/proto-xas-next-entry-20261013-02/`. Preflight first expected an unspecialized two-argument definition and refused the actual one-argument body; its corrected preparation preserves that body. Attempt 01 read the leaf before it existed and ran no guest. Attempt 02's separate KVM pair passes. The publication audit regenerates all nine prior CSVs exactly, reconstructs the initial graphs and every read value, replays every write against full final images, and checks all four cut-store sets without a guest rerun. Analysis, audit, attempts retain these scopes. No new native entry/KOperation, product change, verifier/budget change or whole-image batch occurs. Canonical inputs are reused in place; raw remains compressed.

Recorded command/input/tool observations:

- `proto-xas-next-entry-20261013-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-xas-next-entry-20261013-02/ir-16.log.gz`: !37 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-xas-next-entry-20261013-02/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-xas-next-entry-20261013-02/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-xas-next-entry-20261013-02/compiled/control.log.gz`: libbpf: prog 'next_entry_entry': BPF program load failed: -EINVAL
- `proto-xas-next-entry-20261013-02/publication-audit.log.gz`: "summary": {
- `proto-xas-next-entry-20261013-02/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-xas-next-entry-20261013-02/work/sources/xas-next-entry-verified-steps/control.cpp", "/workspaces/repository/results/proto-xas-next-entry-20261013-02/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-xas-next-entry-20261013-02/work/control"], "rc": 0}
- `proto-xas-next-entry-20261013-02/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-xas-next-entry-20261013-02/native/kernel.log.gz`: [    1.310168] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-xas-next-entry-20261013-02/native/kernel.log.gz`: [    1.325137] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-xas-next-entry-20261013-02/native/kernel.log.gz`: [    1.342192] busybox (72) used greatest stack depth: 13568 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 79 regular files and read 48 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-xas-next-entry-20261013-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-xas-next-entry-20261013-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-xas-next-entry-20261013-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-xas-next-entry-20261013-02.tar.gz.001.csv](proto-xas-next-entry-20261013-02.tar.gz.001.csv).
