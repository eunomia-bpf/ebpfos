# v-container-scope-20261012.tar.gz

Recorded 2026-10-10 from `results/v-container-scope-20261012.tar.gz`. Run date 2026-10-12 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/CONTAINER-SCOPED-20261012.md](../../../experiments/v-verifier/CONTAINER-SCOPED-20261012.md):

> Raw: `results/v-container-scope-20261012/`; CSV. These are host compilation checks, with no new KVM execution. They use WK `wk-20261012T212637Z`'s exact recorded stages and plugin binaries, replacing only the type plugin with the tested container candidate. Source preparation is the earlier scoped five-function extract; it establishes no whole-image inference completeness. The initial attempt used the live newer pass list and failed at the absent `ebpfos-source-loop-progress`; the recorded recipe succeeds. The range callback remains unmodified; propagation still lacks enclosing loop/parent provenance. Original admission remains for WK on an image containing this verifier patch; the currently queued IRQ image predates it. No full run or separate load loop was launched.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-container-scope-20261012/0/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-container-scope-20261012/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/v-container-scope-20261012/sections.so", "-load-pass-plugin=/workspaces/repository/.build/v-container-scope-20261012/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/v-container-scope-20261012/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/.build/v-container-scope-20261012/units/0.bc", "-o", "/workspaces/repository/.build/v-container-scope-20261012/0/idioms.b
- `v-container-scope-20261012/0/idioms.gz`: opt-18: unknown pass name 'ebpfos-source-loop-progress'
- `v-container-scope-20261012/4/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-container-scope-20261012/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/v-container-scope-20261012/sections.so", "-load-pass-plugin=/workspaces/repository/.build/v-container-scope-20261012/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/v-container-scope-20261012/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/.build/v-container-scope-20261012/units/4.bc", "-o", "/workspaces/repository/.build/v-container-scope-20261012/4/idioms.b
- `v-container-scope-20261012/1/idioms.gz`: opt-18: unknown pass name 'ebpfos-source-loop-progress'
- `v-container-scope-20261012/2/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-container-scope-20261012/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/v-container-scope-20261012/sections.so", "-load-pass-plugin=/workspaces/repository/.build/v-container-scope-20261012/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/v-container-scope-20261012/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/.build/v-container-scope-20261012/units/2.bc", "-o", "/workspaces/repository/.build/v-container-scope-20261012/2/idioms.b
- `v-container-scope-20261012/2/idioms.gz`: opt-18: unknown pass name 'ebpfos-source-loop-progress'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 49 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-container-scope-20261012.tar.gz.001.csv](v-container-scope-20261012.tar.gz.001.csv).
