# q-flush-mm-selected-20261004.tar.gz

Recorded 2026-10-10 from `results/q-flush-mm-selected-20261004.tar.gz`. Run date 2026-10-04 (name); workstream Q; stored allocation 2,883,584 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The sibling one-root `flush_tlb_mm_range` cut used the same pinned 1,031-root
> image and IR, feature vector, image-derived IDs, section conventions, and
> native-callee cut, again without source preflight. Raw inputs and failures are
> in `results/q-flush-mm-selected-20261004/run/`. P lowered seven sites but
> left 16 unmapped. Coverage reports `unmapped_inline_asm` with
> `percpu_access:typed_pointer_proof_needed`; LLVM 18.1.3 then failed BPF
> codegen on `couldn't allocate input reg for constraint '{ax}'` and
> `unimplemented opcode: 191`. The result is **0/1 BPF compiled; verifier not
> run**. There was no BPF object for a four-vCPU KVM load or composed run.
> Together with the kernel-range cut, this shows both active TLB hub fallbacks
> hit earlier compiler work before a new TLB opcode can affect admission. The
> unconditional CLI/STI region also retains its separate initial-IF proof
> requirement. This is a one-root diagnostic, not a canonical rerun.
> **Measured movement: zero additional canonical roots unblocked, BPF
> compilations, stock-verifier admissions, or composed functions.**

Recorded command/input/tool observations:

- `q-flush-mm-selected-20261004/run/work/2522/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/q-flush-mm-selected-20261004/run/work/2522/optimized.bc -o /workspaces/repository/results/q-flush-mm-selected-20261004/run/objects/2522.o

Observed results (source statements, including failed attempts):

- `q-flush-mm-selected-20261004/run/work/2522/codegen.log`: error: couldn't allocate input reg for constraint '{ax}' at line 8662767
- `q-flush-mm-selected-20261004/run/work/2522/codegen.log`: LLVM ERROR: unimplemented opcode: 191
- `q-flush-mm-selected-20261004/run/inventory/functions.tsv`: rows=20895
- `q-flush-mm-selected-20261004/run/inventory/functions.tsv`: numeric.internal_calls.count=20895
- `q-flush-mm-selected-20261004/run/inventory/functions.tsv`: numeric.donor_calls.count=20895
- `q-flush-mm-selected-20261004.tar.gz:artifact-counts`: regular_files=79
- `q-flush-mm-selected-20261004.tar.gz:artifact-counts`: member_bytes=13799976
- `q-flush-mm-selected-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=11

The extract contains 12,953 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 79 regular files and read 51 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-flush-mm-selected-20261004.tar.gz.001.csv](q-flush-mm-selected-20261004.tar.gz.001.csv), [q-flush-mm-selected-20261004.tar.gz.002.csv](q-flush-mm-selected-20261004.tar.gz.002.csv).
