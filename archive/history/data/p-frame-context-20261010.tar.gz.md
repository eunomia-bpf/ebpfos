# p-frame-context-20261010.tar.gz

Recorded 2026-10-10 from `results/p-frame-context-20261010.tar.gz`. Run date 2026-10-10 (name); workstream P; stored allocation 114,688 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Frame-context raw/CSV: `results/p-frame-context-20261010/` retains the scoped C++ probe, partial source IR, matched assembly object, rejected header overlays and commands. LLVM 18.1.3 derives argument 3 `[64,65537)` at the actual `sha256_finup_2x` call. Passing that fact into the MC body still fails at `pc.2042`: the offset range is `[65,2147483769)`, beyond the 128-byte frame for an eight-byte access. A PHI-range trial also fails unchanged. Counter and finalization-state joins need further proof; no range is assumed for independent entries. No product edit, stock load, execution or whole-image batch. Existing all-120 results remain the immediate-port run below. Completed WK has no P-owned admission loss; core hubs retain the previously recorded descriptor/U/V obligations.

Recorded command/input/tool observations:

- `p-frame-context-20261010/build-command.txt`: clang++-18 $(llvm-config-18 --cxxflags) -std=c++17 -O0 -ivfsoverlay results/p-frame-context-20261010/candidate-vfs.json results/p-frame-context-20261010/context_probe.cpp -o .build/p-frame-context-probe $(llvm-config-18 --ldflags --system-libs --libs all)
- `p-frame-context-20261010/compiler-identity.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `p-frame-context-20261010/context-probe-object.json`: [0].baseline_failure=indexed local memory access lacks a proved frame bound at pc.2042
- `p-frame-context-20261010/context-probe-object.json`: [0].bounded_failure=indexed local memory access lacks a proved frame bound at pc.2042
- `p-frame-context-20261010/context-probe.json`: [0].baseline_failure=non-general-purpose memory base requires typed data binding
- `p-frame-context-20261010.tar.gz:artifact-counts`: regular_files=29
- `p-frame-context-20261010.tar.gz:artifact-counts`: member_bytes=497729
- `p-frame-context-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 29 regular files and read 17 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-frame-context-20261010.tar.gz.001.csv](p-frame-context-20261010.tar.gz.001.csv).
