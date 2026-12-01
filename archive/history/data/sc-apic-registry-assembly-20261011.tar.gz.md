# sc-apic-registry-assembly-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-apic-registry-assembly-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/APIC-REGISTRY-ASSEMBLY-20261011.md](../../archive/experiments/sc-static-calls/APIC-REGISTRY-ASSEMBLY-20261011.md):

> A module-assembly store references a slot by symbol, without an LLVM global
> use. The initial registry check incorrectly certifies that slot immutable.
> The new control fails the initial header; the repair retains the producer
> while refusing storage closure. An inline symbolic writer also stays open;
> ordinary table/guard controls still pass. Earlier partial APIC storage facts
> were already open, so this guard does not invalidate their four recovered
> producers. Precise assembly effects remain necessary before full closure.
>
> Key CSV. Failed source/header/log,
> corrected source and controls: `results/sc-apic-registry-assembly-20261011.tar.gz`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-apic-registry-assembly-20261011/manifest.json`: assembly-boundary-failed.cpp=e960632bcd5f0de37686295b6c56e30fb9cecbecf8eaea40ef8092473fd34104
- `sc-apic-registry-assembly-20261011/registry-assembly-final.log`: Linker object registrations: exact source slots and guarded cursors retained; unchecked, volatile, mutable, escaped, missing, assembly and changed-stride inputs remain uncertain: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 15 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-apic-registry-assembly-20261011.tar.gz.001.csv](sc-apic-registry-assembly-20261011.tar.gz.001.csv).
