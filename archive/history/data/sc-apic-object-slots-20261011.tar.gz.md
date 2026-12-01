# sc-apic-object-slots-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-apic-object-slots-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/APIC-POINTER-STORES-20261011.md](../../archive/experiments/sc-static-calls/APIC-POINTER-STORES-20261011.md):

> All 31 reads of `apic` retain `apic_physflat` and `apic_noop`, as does the
> assignment in `apic_install_driver`. Mutable storage, public parameter inputs
> and incomplete registration storage remain unknown. Missing driver producers
> do not explain the current APIC binding barrier. No extra rule or proposed
> compiler control is retained.
>
> Key CSV. LLVM 18.1.3 query, frozen compiler
> inputs and unused control proposal: `results/sc-apic-object-slots-20261011.tar.gz`.
> Canonical IR/BTF/ELF are read in place; no full-image batch is launched.

Recorded command/input/tool observations:

- `sc-apic-object-slots-20261011/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `sc-apic-object-slots-20261011/manifest.json`: verdict.json=eb2eb65824c3475ffc664aeda52aba228f7b0921ad6e1e5fb329216c47a16356
- `sc-apic-object-slots-20261011/manifest.json`: snapshot/tools/componentizer/idioms/scalar_shift_counts.h=84ddc56e48df1688c47a9d2ec2c404ba776cbd9fb13bec6c8060e8c307171471
- `sc-apic-object-slots-20261011/manifest.json`: snapshot/tools/componentizer/static_calls/pass.cpp=afd279b4010bf3a853c7f7282293f165b0678632bae9b934140712a816a64853

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 202 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-apic-object-slots-20261011.tar.gz.001.csv](sc-apic-object-slots-20261011.tar.gz.001.csv).
