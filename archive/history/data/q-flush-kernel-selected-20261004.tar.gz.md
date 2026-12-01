# q-flush-kernel-selected-20261004.tar.gz

Recorded 2026-10-10 from `results/q-flush-kernel-selected-20261004.tar.gz`. Run date 2026-10-04 (name); workstream Q; stored allocation 2,879,488 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> A one-root run of `flush_tlb_kernel_range` used the pinned 1,031-root
> matching image and IR, its four-vCPU feature vector, image-derived KOperation
> IDs, section conventions, and a native-callee cut. It deliberately omitted
> source preflight to test the active fallback. Raw flags, compiler identity,
> forms, and failure logs are in
> `results/q-flush-kernel-selected-20261004/run/`. The result was **0/1 BPF
> compiled**: coverage reports `percpu_access:typed_pointer_proof_needed`,
> and Clang reports `couldn't allocate input reg for constraint '{ax}'`.
> There was no BPF object to load or execute in KVM. This is a one-root
> diagnostic, not a full canonical rerun; it does not establish that all TLB
> alternatives were removed from the final IR. A new TLB KOperation alone
> would not clear the observed first failure. **Measured movement: zero
> additional canonical roots unblocked, BPF compilations, verifier admissions,
> or composed functions.**

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `q-flush-kernel-selected-20261004/run/work/2526/codegen.log`: error: couldn't allocate input reg for constraint '{ax}' at line 8662767
- `q-flush-kernel-selected-20261004/run/work/2526/codegen-unoptimized.log`: error: couldn't allocate input reg for constraint '{ax}' at line 8662767
- `q-flush-kernel-selected-20261004/run/inventory/functions.tsv`: rows=20895
- `q-flush-kernel-selected-20261004/run/inventory/functions.tsv`: numeric.internal_calls.count=20895
- `q-flush-kernel-selected-20261004/run/inventory/functions.tsv`: numeric.donor_calls.count=20895
- `q-flush-kernel-selected-20261004.tar.gz:artifact-counts`: regular_files=77
- `q-flush-kernel-selected-20261004.tar.gz:artifact-counts`: member_bytes=13786591
- `q-flush-kernel-selected-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=11

The extract contains 12,901 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 77 regular files and read 49 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-flush-kernel-selected-20261004.tar.gz.001.csv](q-flush-kernel-selected-20261004.tar.gz.001.csv), [q-flush-kernel-selected-20261004.tar.gz.002.csv](q-flush-kernel-selected-20261004.tar.gz.002.csv).
