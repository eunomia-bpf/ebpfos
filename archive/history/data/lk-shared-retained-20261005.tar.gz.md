# lk-shared-retained-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-shared-retained-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 73,728 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **U/I/R/M3/S shared retained-body handoff (2026-10-05):** identical private
> helpers in several cut caches now coalesce into one ELF body without a separate
> helper unit/native FUNC. LLVM compares executable bodies after symbol/type
> remapping; source ABI/type, non-debug producer metadata and writable-state
> checks remain. Stale bodies and different real callback inventories refuse;
> explicit authoritative units retain precedence. No cached body rewritten.
> Real two-export entry/publication/link host pipeline opens **2 programs /
> 3 source functions / 4 planned copies / duplication 1.33 / global 3, static 0**.
> Four-vCPU stock #108 KVM loads that ordinary source fixture and passes **48
> test-run comparisons**, **verification 128 us**, scope joins **0**. This is
> source-subprogram execution, not native typed publication. Retained #17 admits
> the object but lacks test-run support; the failed invocation is preserved.
> Successful full guest: **programs loaded 2 / admitted fixture functions 3 /
> costs unmeasured / linked BusyBox composed 0 / BusyBox gain 0**. Across all
> three guest attempts libbpf loaded six programs (same three source functions).
> R's latest completed c775 result is **747 built / 19 bound / 17 exercised /
> 16 clean running of 1,009**; its largest admission cluster is 322 native kfunc
> permission failures, including locking imports. These component fixtures are
> not a paired R improvement. General L1 import emission/full linked publication
> remain open. Raw `results/lk-shared-retained-20261005.tar.gz`; 36 shared-body host
> comparisons plus ABI/pointee/indirect/import/collection co [context excerpt ends]

Recorded command/input/tool observations:

- `lk-shared-retained-20261005/collection/commands.log`: COMMAND clang -g -O1 -c /tmp/lk-collection-xbr5xv01/image.c -o /tmp/lk-collection-xbr5xv01/image.o
- `lk-shared-retained-20261005/collection/commands.log`: COMMAND pahole -J /tmp/lk-collection-xbr5xv01/image.o
- `lk-shared-retained-20261005/collection/commands.log`: COMMAND /workspaces/repository/.build/m3-cpp-port/btf-versions --btf /tmp/lk-collection-xbr5xv01/image.o --out /tmp/lk-collection-xbr5xv01/types.json

Observed results (source statements, including failed attempts):

- `lk-shared-retained-20261005/candidate-metadata-refusal.log`: component retained body mismatch: helper
- `lk-shared-retained-20261005/collection/commands.log`: actual linked import BTF function type mismatch: foo
- `lk-shared-retained-20261005/authoritative-calls.tsv`: rows=2
- `lk-shared-retained-20261005/authoritative-calls.tsv`: counts.kind.compiled_direct=2
- `lk-shared-retained-20261005/authoritative-layout.tsv`: rows=3
- `lk-shared-retained-20261005.tar.gz:artifact-counts`: member_bytes=317694
- `lk-shared-retained-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=16
- `lk-shared-retained-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 219 regular files and read 144 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-shared-retained-20261005/execution-full-kvm/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-shared-retained-20261005/execution-kvm/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-shared-retained-20261005.tar.gz.001.csv](lk-shared-retained-20261005.tar.gz.001.csv).
