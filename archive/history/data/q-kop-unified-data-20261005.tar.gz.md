# q-kop-unified-data-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-unified-data-20261005.tar.gz`. Run date 2026-10-05 (name); workstream Q; stored allocation 65,536 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> Raw compiler data, host tests, source snapshots and guest output:
> `results/q-kop-unified-data-20261005/`. The temporary image and VM filesystem
> were removed after the run. No compiler semantics, descriptor data or kernel
> code changed; no full codegen/admission/composed census was repeated.
> Measured movement: **roots unblocked +0; no admission or composed-function
> gain established**. The preceding canonical inventory and source acceptance
> results are unchanged.

Recorded command/input/tool observations:

- `q-kop-unified-data-20261005/kvm/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 01:16:38 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-unified-data-20261005/koperation-data.md`: MCContext is alive. Unresolved fixups are rejected. Literal source bytes are
- `q-kop-unified-data-20261005/koperation-data.md`: and symbolic data expressions, require source lifting and are rejected here.
- `q-kop-unified-data-20261005/koperation-data.md`: `p-x86-koperation-data` module pass emits the existing L1 data headers and
- `q-kop-unified-data-20261005/koperation-data.md`: clang++ -fPIC -shared -O2 tools/componentizer/plan/x86_ir_pass.cpp \
- `q-kop-unified-data-20261005/koperation-data.md`: opt -load-pass-plugin=results/p.so -passes=p-x86-koperation-data \
- `q-kop-unified-data-20261005/README.md`: 384 executions, four rejected negatives. Guest and image digest under kvm/.
- `q-kop-unified-data-20261005.tar.gz:artifact-counts`: regular_files=34
- `q-kop-unified-data-20261005.tar.gz:artifact-counts`: member_bytes=700133

The extract contains 9,965 observation/field/table rows from 7 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 34 regular files and read 16 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-unified-data-20261005.tar.gz.001.csv](q-kop-unified-data-20261005.tar.gz.001.csv), [q-kop-unified-data-20261005.tar.gz.002.csv](q-kop-unified-data-20261005.tar.gz.002.csv).
