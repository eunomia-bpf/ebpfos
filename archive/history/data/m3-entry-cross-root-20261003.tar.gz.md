# m3-entry-cross-root-20261003.tar.gz

Recorded 2026-10-10 from `results/m3-entry-cross-root-20261003.tar.gz`. Run date 2026-10-03 (name); workstream M3; stored allocation 39,706,624 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/m3-busybox-set/entry-root-cross-store.md](../../../docs/history/toolchain-before-end-state/m3-busybox-set/entry-root-cross-store.md):

> Raw control: `results/m3-entry-root-self-pointer-20261003/full/`. Raw
> candidate: `results/m3-entry-cross-root-20261003/full/` (coverage, pinned
> plugin sources and two guest logs). Both KVM batches reached `F_GUEST_END`;
> `run-kvm.sh` uses `-enable-kvm -smp 4`. The candidate's `root.cpp` is the
> working-tree pass snapshot used in this trial, SHA-256
> `e9b565b5eafb11040834d575d58d6033e0c68472cdc53ad6174fbf3f8091575f`.
> `inputs.json` records the pinned F/P/U revision `04fe5fdc`; the pass snapshot
> is identified by the source hash above. Clang/LLVM 18.1.3; matching image
> SHA-256 `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.

Recorded command/input/tool observations:

- `m3-entry-cross-root-20261003/targeted/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m3-entry-cross-root-20261003/targeted/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/work/6345/abi.bc -o /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/objects/6345.o
- `m3-entry-cross-root-20261003/targeted/work/14314/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/work/14314/abi.bc -o /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/objects/14314.o

Observed results (source statements, including failed attempts):

- `m3-entry-cross-root-20261003/targeted/guests/0/guest.log`: libbpf: prog 'f_probe_entry': BPF program load failed: Permission denied
- `m3-entry-cross-root-20261003/targeted/guests/0/guest.log`: libbpf: prog 'f_probe_entry': failed to load: -13
- `m3-entry-cross-root-20261003/targeted/whole-forms.tsv`: rows=52429
- `m3-entry-cross-root-20261003/targeted/whole-forms.tsv`: counts.kind.module_asm=15375
- `m3-entry-cross-root-20261003/targeted/whole-forms.tsv`: counts.kind.asm=32451
- `m3-entry-cross-root-20261003.tar.gz:artifact-counts`: regular_files=3474
- `m3-entry-cross-root-20261003.tar.gz:artifact-counts`: member_bytes=78539726
- `m3-entry-cross-root-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=12

The extract contains 35,009 observation/field/table rows from 65 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,474 regular files and read 3,433 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-entry-cross-root-20261003.tar.gz.001.csv](m3-entry-cross-root-20261003.tar.gz.001.csv), [m3-entry-cross-root-20261003.tar.gz.002.csv](m3-entry-cross-root-20261003.tar.gz.002.csv), [m3-entry-cross-root-20261003.tar.gz.003.csv](m3-entry-cross-root-20261003.tar.gz.003.csv), [m3-entry-cross-root-20261003.tar.gz.004.csv](m3-entry-cross-root-20261003.tar.gz.004.csv).
