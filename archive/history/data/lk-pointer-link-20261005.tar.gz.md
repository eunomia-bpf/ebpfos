# lk-pointer-link-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-pointer-link-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 1,564,672 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Paired four-vCPU stock #58 KVM: rejected **0/0** before; **1 program / 1 fixture
> member** admitted after, **0 global / 1 static source member**, duplication 1.0,
> scope joins 0, verifier 500 us. On frozen #59, the actual linked object passes
> I/S's existing `428600c3` native pointer oracle: two program copies loaded,
> one unique fixture function, 3,000 comparisons, pointer identity/NULL and rebind
> pass, zero fallbacks. Raw `results/lk-pointer-link-20261005/` includes an initial
> shared-runner argument mismatch with no execution. **Per-call costs unmeasured /
> BusyBox composed 0**, no cohort gain. Current pin **992/4a73** still needs fresh
> R composition. Multiple pointer exports need distinct compiler-owned map
> identities; duplicate writable state is still refused. No removed producer used.

Recorded command/input/tool observations:

- `lk-pointer-link-20261005/admission-controls/commands.log`: COMMAND clang -O1 -g -emit-llvm -c /tmp/lk-admission-units-jiso9qbg/source.c -o /tmp/lk-admission-units-jiso9qbg/source.bc
- `lk-pointer-link-20261005/admission-controls/commands.log`: COMMAND clang -O1 -g -c /tmp/lk-admission-units-jiso9qbg/source.c -o /tmp/lk-admission-units-jiso9qbg/image.o
- `lk-pointer-link-20261005/admission-controls/commands.log`: COMMAND pahole -J /tmp/lk-admission-units-jiso9qbg/image.o

Observed results (source statements, including failed attempts):

- `lk-pointer-link-20261005/admission-controls/commands.log`: compiled admission/export mismatch: ebpfos_program_a7937b64b8ca
- `lk-pointer-link-20261005/admission-controls/stale-refusal.log`: compiled admission/export mismatch: ebpfos_program_a7937b64b8ca
- `lk-pointer-link-20261005/admission-controls/layout.tsv`: rows=7
- `lk-pointer-link-20261005/admission-controls/static-entries.tsv`: rows=2
- `lk-pointer-link-20261005/admission-controls/commands.log`: COMMAND opt -load-pass-plugin=/workspaces/repository/.build/i-indirect/typed-live/route_entry.so -passes=ebpfos-route-entry,verify /tmp/lk-admission-units-jiso9qbg/cut/units/0.bc -o /tmp/lk-admission-units-jiso9qbg/first.bc
- `lk-pointer-link-20261005/kvm-before/console.log`: stack depth 16+0+0
- `lk-pointer-link-20261005/kvm-before/console.log`: processed 14 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0
- `lk-pointer-link-20261005/kvm-before/console.log`: LK_COMPONENT_RESULT object=/object-0.o rc=-22 object_programs=1 programs_loaded=0 admitted_functions=0 global=0 static=0 member_copies=0 verification_load_wall_ns=8472878 per_call_cost=unmeasured composed_count=0 execution=not_run

The extract contains 267,923 observation/field/table rows from 38 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 80 regular files and read 71 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-pointer-link-20261005.tar.gz.001.csv](lk-pointer-link-20261005.tar.gz.001.csv), [lk-pointer-link-20261005.tar.gz.002.csv](lk-pointer-link-20261005.tar.gz.002.csv), [lk-pointer-link-20261005.tar.gz.003.csv](lk-pointer-link-20261005.tar.gz.003.csv), [lk-pointer-link-20261005.tar.gz.004.csv](lk-pointer-link-20261005.tar.gz.004.csv), [lk-pointer-link-20261005.tar.gz.005.csv](lk-pointer-link-20261005.tar.gz.005.csv), [lk-pointer-link-20261005.tar.gz.006.csv](lk-pointer-link-20261005.tar.gz.006.csv), [lk-pointer-link-20261005.tar.gz.007.csv](lk-pointer-link-20261005.tar.gz.007.csv), [lk-pointer-link-20261005.tar.gz.008.csv](lk-pointer-link-20261005.tar.gz.008.csv), [lk-pointer-link-20261005.tar.gz.009.csv](lk-pointer-link-20261005.tar.gz.009.csv), [lk-pointer-link-20261005.tar.gz.010.csv](lk-pointer-link-20261005.tar.gz.010.csv), [lk-pointer-link-20261005.tar.gz.011.csv](lk-pointer-link-20261005.tar.gz.011.csv), [lk-pointer-link-20261005.tar.gz.012.csv](lk-pointer-link-20261005.tar.gz.012.csv), [lk-pointer-link-20261005.tar.gz.013.csv](lk-pointer-link-20261005.tar.gz.013.csv), [lk-pointer-link-20261005.tar.gz.014.csv](lk-pointer-link-20261005.tar.gz.014.csv), [lk-pointer-link-20261005.tar.gz.015.csv](lk-pointer-link-20261005.tar.gz.015.csv), [lk-pointer-link-20261005.tar.gz.016.csv](lk-pointer-link-20261005.tar.gz.016.csv), [lk-pointer-link-20261005.tar.gz.017.csv](lk-pointer-link-20261005.tar.gz.017.csv), [lk-pointer-link-20261005.tar.gz.018.csv](lk-pointer-link-20261005.tar.gz.018.csv), [lk-pointer-link-20261005.tar.gz.019.csv](lk-pointer-link-20261005.tar.gz.019.csv), [lk-pointer-link-20261005.tar.gz.020.csv](lk-pointer-link-20261005.tar.gz.020.csv), [lk-pointer-link-20261005.tar.gz.021.csv](lk-pointer-link-20261005.tar.gz.021.csv), [lk-pointer-link-20261005.tar.gz.022.csv](lk-pointer-link-20261005.tar.gz.022.csv), [lk-pointer-link-20261005.tar.gz.023.csv](lk-pointer-link-20261005.tar.gz.023.csv), [lk-pointer-link-20261005.tar.gz.024.csv](lk-pointer-link-20261005.tar.gz.024.csv), [lk-pointer-link-20261005.tar.gz.025.csv](lk-pointer-link-20261005.tar.gz.025.csv), [lk-pointer-link-20261005.tar.gz.026.csv](lk-pointer-link-20261005.tar.gz.026.csv), [lk-pointer-link-20261005.tar.gz.027.csv](lk-pointer-link-20261005.tar.gz.027.csv), [lk-pointer-link-20261005.tar.gz.028.csv](lk-pointer-link-20261005.tar.gz.028.csv), [lk-pointer-link-20261005.tar.gz.029.csv](lk-pointer-link-20261005.tar.gz.029.csv), [lk-pointer-link-20261005.tar.gz.030.csv](lk-pointer-link-20261005.tar.gz.030.csv), [lk-pointer-link-20261005.tar.gz.031.csv](lk-pointer-link-20261005.tar.gz.031.csv), [lk-pointer-link-20261005.tar.gz.032.csv](lk-pointer-link-20261005.tar.gz.032.csv), [lk-pointer-link-20261005.tar.gz.033.csv](lk-pointer-link-20261005.tar.gz.033.csv), [lk-pointer-link-20261005.tar.gz.034.csv](lk-pointer-link-20261005.tar.gz.034.csv), [lk-pointer-link-20261005.tar.gz.035.csv](lk-pointer-link-20261005.tar.gz.035.csv), [lk-pointer-link-20261005.tar.gz.036.csv](lk-pointer-link-20261005.tar.gz.036.csv), [lk-pointer-link-20261005.tar.gz.037.csv](lk-pointer-link-20261005.tar.gz.037.csv), [lk-pointer-link-20261005.tar.gz.038.csv](lk-pointer-link-20261005.tar.gz.038.csv), [lk-pointer-link-20261005.tar.gz.039.csv](lk-pointer-link-20261005.tar.gz.039.csv), [lk-pointer-link-20261005.tar.gz.040.csv](lk-pointer-link-20261005.tar.gz.040.csv), [lk-pointer-link-20261005.tar.gz.041.csv](lk-pointer-link-20261005.tar.gz.041.csv), [lk-pointer-link-20261005.tar.gz.042.csv](lk-pointer-link-20261005.tar.gz.042.csv).
