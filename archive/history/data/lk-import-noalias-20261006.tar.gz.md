# lk-import-noalias-20261006.tar.gz

Recorded 2026-10-10 from `results/lk-import-noalias-20261006.tar.gz`. Run date 2026-10-06 (name); workstream LK; stored allocation 36,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/U/I/M3/S alias/boundary handoff (2026-10-06):** component resolution
> clears native `noalias` result summaries on functions/calls, including
> transitive members. Same-BTF pointer-alias replacement previously caused six
> wrong results in source mode and six after real U cutting; current passes all
> 12, with six unchanged native allocator controls (30 paired host comparisons;
> current-only 18). Cache bytes and BTF prototypes stay unchanged. The `.text`
> provider control also reproduces unsafe static retry after LLVM linking drops
> the declaration's metadata. LK now honors incoming component-call contracts;
> that import refuses static retry while ordinary `middle` still permits it.
> Member/refusal and dependency/SCC controls pass. 9acf/981 M3 before/after plans
> are identical: 5,221 accepted image bindings, 5,705 other refusals, 19,189
> native candidates and 13 cyclic SCCs. Planning grants no runtime authority.
> Four-vCPU 9acf Linux7.1.8#2 rejects global middle/imported pointer returns,
> respectively 106/96 us; actual BTF global/static 4/0 and 3/1, including root;
> copies4/duplication1.0/pairs0. **Loaded0 / admitted0 / costs unmeasured /
> linked BusyBox composed0 / gain0**. R's separate completed e8e round reports
> 23 clean/26 bound on1,020; no LK gain inferred. Full L1 import emission and
> linked publication remain open. Raw `results/lk-import-noalias-20261006.tar.gz`
> and `results/lk-import-noalias-boundary-20261006.tar.gz`; completed own scratch
> archived/removed. No removed producer or global memory lock/queue/cap added.

Recorded command/input/tool observations:

- `lk-import-noalias-20261006/returned/commands.log`: COMMAND clang -g -O0 -Xclang -disable-O0-optnone -emit-llvm -c /workspaces/repository/.build/lk-component-linker/returned/source.c -o /workspaces/repository/.build/lk-component-linker/returned/raw.bc
- `lk-import-noalias-20261006/returned/commands.log`: COMMAND opt -passes=function(mem2reg),cgscc(function-attrs),verify /workspaces/repository/.build/lk-component-linker/returned/raw.bc -o /workspaces/repository/.build/lk-component-linker/returned/source.bc
- `lk-import-noalias-20261006/returned/commands.log`: COMMAND clang -g -O1 -emit-llvm -c /workspaces/repository/.build/lk-component-linker/returned/replacement.c -o /workspaces/repository/.build/lk-component-linker/returned/replacement.bc

Observed results (source statements, including failed attempts):

- `lk-import-noalias-20261006/kvm/console.log`: libbpf: prog 'root': BPF program load failed: -EINVAL
- `lk-import-noalias-20261006/kvm/console.log`: libbpf: prog 'root': failed to load: -EINVAL
- `lk-import-noalias-20261006/returned/native-calls.tsv`: rows=3
- `lk-import-noalias-20261006/returned/native-calls.tsv`: counts.kind.import_boundary=1
- `lk-import-noalias-20261006/returned/native-calls.tsv`: counts.kind.compiled_direct=2
- `lk-import-noalias-20261006.tar.gz:artifact-counts`: member_bytes=170213
- `lk-import-noalias-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=11
- `lk-import-noalias-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 91 regular files and read 67 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-import-noalias-20261006/returned/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-import-noalias-20261006/host/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-import-noalias-20261006/current-only/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-import-noalias-20261006/nonnull/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-import-noalias-20261006.tar.gz.001.csv](lk-import-noalias-20261006.tar.gz.001.csv).
