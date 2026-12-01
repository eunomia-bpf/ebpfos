# proto-klist-init-20261014-01.tar.gz

Recorded 2026-10-10 from `results/proto-klist-init-20261014-01.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/klist-init-verified-steps/README.md](../../../experiments/proto/archive/loops/klist-init-verified-steps/README.md):

> Compressed raw: `results/proto-klist-init-20261014-preflight/` and `results/proto-klist-init-20261014-01/`; analysis, attempts, measurements, coverage. Both guests pass on the first run. A report-only access-width assertion initially expected a space where LLVM prints a comma; the original report/failure and repaired report remain compressed, with no guest or compiler rerun. Canonical IR/BTF/images are reused in place; no whole-image batch runs.

Recorded command/input/tool observations:

- `proto-klist-init-20261014-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-klist-init-20261014-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !15, splitDebugInlining: false, nameTableKind: None)
- `proto-klist-init-20261014-01/ir-16.log.gz`: !41 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-klist-init-20261014-01/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-klist-init-20261014-01/compiled/control.log.gz`: libbpf: prog 'klist_init_entry': BPF program load failed: -EINVAL
- `proto-klist-init-20261014-01/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-klist-init-20261014-01/work/sources/klist-init-verified-steps/control.cpp", "/workspaces/repository/results/proto-klist-init-20261014-01/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-klist-init-20261014-01/work/control"], "rc": 0}
- `proto-klist-init-20261014-01/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-klist-init-20261014-01/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-klist-init-20261014-01/native/kernel.log.gz`: [    0.508584] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-klist-init-20261014-01/native/kernel.log.gz`: [    0.511087] busybox (72) used greatest stack depth: 13848 bytes left
- `proto-klist-init-20261014-01/native/kernel.log.gz`: [    0.518643] busybox (75) used greatest stack depth: 12848 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 91 regular files and read 55 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-klist-init-20261014-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-klist-init-20261014-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-klist-init-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-klist-init-20261014-01.tar.gz.001.csv](proto-klist-init-20261014-01.tar.gz.001.csv).
