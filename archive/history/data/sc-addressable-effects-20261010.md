# sc-addressable-effects-20261010

Recorded 2026-10-10 from `results/sc-addressable-effects-20261010`. Run date 2026-10-10 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc addressable effects 20261010. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-addressable-effects-20261010/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

The saved C++ probe analyzes call effects in the canonical source functions `task_sched_runtime`, `__dentry_path`, `prepend_path` and the named Zstandard decompression functions. It computes whether each call reads or writes addressable memory, alongside the call’s declared argument, inaccessible and other memory effects, prefetch flag and operand-bundle flag. The [CSV](sc-addressable-effects-20261010.001.csv) and following pages preserve those per-call fields under original `source_lines` coordinates. The saved `before.log` reports that function bodies and call attributes stayed unchanged; the adjacent extract retains that diagnostic and source commit.

This snapshot contains the before measurement and build-control files, without a completed after comparison. It establishes the recorded source-analysis observations, not an improvement over the before implementation. The probe explicitly skips callback discovery. It supplies no closed callback target set, verifier admission or guest execution. Those limits still apply to the current compiler; no compiler was rerun for this record.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 9 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [sc-addressable-effects-20261010.001.csv](sc-addressable-effects-20261010.001.csv), [sc-addressable-effects-20261010.002.csv](sc-addressable-effects-20261010.002.csv), [sc-addressable-effects-20261010.003.csv](sc-addressable-effects-20261010.003.csv), [sc-addressable-effects-20261010.004.csv](sc-addressable-effects-20261010.004.csv).

The SC workstream subsequently archived the completed comparison. Its [archive analysis](sc-addressable-effects-20261010.tar.gz.md) and adjacent CSVs include the after measurements and controls; this directory record retains the earlier inspection snapshot. Raw availability is recorded in the inventory.
