# v-btf-imports-20261005.tar.gz

Recorded 2026-10-10 from `results/v-btf-imports-20261005.tar.gz`. Run date 2026-10-05 (name); workstream V; stored allocation 149,020,672 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Clang/LLVM 18.1.3, matching-image Linux 7.1.8 and frozen libbpf `cc0b1e61...`
> are unchanged. Image SHA-256:
> `7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
> Raw evidence: `results/v-btf-imports-20261005.tar.gz`; per-root decisions:
> comparison table.

Recorded command/input/tool observations:

- `v-btf-imports-20261005/annotation-iterator-failed.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/v-btf-types/btf-types.so -passes=ebpfos-btf-types,verify /workspaces/repository/results/v-btf-imports-20261005/work/11336/target.bc -o /workspaces/repository/results/v-btf-imports-20261005/work/11336/final.bc
- `v-btf-imports-20261005/retarget-missing-table.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/v-btf-types/lifter.so -passes=p-x86-lower,verify /workspaces/repository/results/v-btf-imports-20261005/inputs/3418.bc -o /workspaces/repository/results/v-btf-imports-20261005/work/3418/target.bc
- `v-btf-imports-20261005/context/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `v-btf-imports-20261005/annotation-iterator-failed.log`: opt: /usr/lib/llvm-18/include/llvm/Support/Casting.h:692: auto llvm::cast_if_present(const Y &) [X = llvm::DINode, Y = llvm::MDOperand]: Assertion `isa<X>(Val) && "cast_if_present<Ty>() argument of incompatible type!"' failed.
- `v-btf-imports-20261005/retarget-missing-table.log`: LLVM ERROR: P_X86_TABLE is required
- `v-btf-imports-20261005/annotation-iterator-failed.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/v-btf-types/btf-types.so -passes=ebpfos-btf-types,verify /workspaces/repository/results/v-btf-imports-20261005/work/11336/target.bc -o /workspaces/repository/results/v-btf-imports-20261005/work/11336/final.bc
- `v-btf-imports-20261005/annotation-iterator-failed.log`: #9 0x00007201f7f7edb0 (anonymous namespace)::erasedImportPointer((anonymous namespace)::ImageTypes&, llvm::Function&, btf_type const*)::$_0::operator()(unsigned int, llvm::DIType*) const btf_type_pass.cpp:0:0
- `v-btf-imports-20261005.tar.gz:artifact-counts`: regular_files=1505
- `v-btf-imports-20261005.tar.gz:artifact-counts`: member_bytes=318022089
- `v-btf-imports-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=300

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,505 regular files and read 786 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-btf-imports-20261005/tag-native.json: JSON parsing failed; preserved diagnostic lines only

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-btf-imports-20261005.tar.gz.001.csv](v-btf-imports-20261005.tar.gz.001.csv).
