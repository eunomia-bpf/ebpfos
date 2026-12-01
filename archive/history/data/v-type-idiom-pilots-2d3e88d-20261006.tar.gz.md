# v-type-idiom-pilots-2d3e88d-20261006.tar.gz

Recorded 2026-10-10 from `results/v-type-idiom-pilots-2d3e88d-20261006.tar.gz`. Run date 2026-10-06 (name); workstream V; stored allocation 58,753,024 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> `results/v-type-idiom-pilots-2d3e88d-20261006.tar.gz` retains source cut inputs,
> all diagnostic and runtime objects, effective recipes, frozen C++ artifacts
> and sources, native image/ELF/config/map, Kbuild commands/logs, native metadata,
> helper/form audits, all five guest transcripts (including the failed
> composition), and complete per-idiom outcomes. The retained image/ELF and
> small source cuts are explicitly cited here; the large whole-kernel IR stays
> on the canonical PVC. The old completed 6531 results remain compressed.

Recorded command/input/tool observations:

- `v-type-idiom-pilots-2d3e88d-20261006/11473-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/v-idioms-2d3e88d/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/v-idioms-2d3e88d/functions/11473/entry.bc -o /workspaces/repository/.build/v-idioms-2d3e88d/functions/11473/entry-0.bc
- `v-type-idiom-pilots-2d3e88d-20261006/11474-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/v-idioms-2d3e88d/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/v-idioms-2d3e88d/functions/11474/entry.bc -o /workspaces/repository/.build/v-idioms-2d3e88d/functions/11474/entry-0.bc
- `v-type-idiom-pilots-2d3e88d-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #10 SMP PREEMPT Tue Oct  6 18:08:32 UTC 2026

Observed results (source statements, including failed attempts):

- `v-type-idiom-pilots-2d3e88d-20261006/11473-entry-0.log`: LLVM ERROR: publish_entry_nonstruct_pointer_result
- `v-type-idiom-pilots-2d3e88d-20261006/11474-entry-0.log`: LLVM ERROR: publish_entry_nonstruct_pointer_result
- `v-type-idiom-pilots-2d3e88d-20261006/11473-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/v-idioms-2d3e88d/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/v-idioms-2d3e88d/functions/11473/entry.bc -o /workspaces/repository/.build/v-idioms-2d3e88d/functions/11473/entry-0.bc
- `v-type-idiom-pilots-2d3e88d-20261006.tar.gz:artifact-counts`: member_bytes=240065041
- `v-type-idiom-pilots-2d3e88d-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=18
- `v-type-idiom-pilots-2d3e88d-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=15

The extract contains 41,504 observation/field/table rows from 123 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,053 regular files and read 499 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-type-idiom-pilots-2d3e88d-20261006.tar.gz.001.csv](v-type-idiom-pilots-2d3e88d-20261006.tar.gz.001.csv), [v-type-idiom-pilots-2d3e88d-20261006.tar.gz.002.csv](v-type-idiom-pilots-2d3e88d-20261006.tar.gz.002.csv), [v-type-idiom-pilots-2d3e88d-20261006.tar.gz.003.csv](v-type-idiom-pilots-2d3e88d-20261006.tar.gz.003.csv), [v-type-idiom-pilots-2d3e88d-20261006.tar.gz.004.csv](v-type-idiom-pilots-2d3e88d-20261006.tar.gz.004.csv), [v-type-idiom-pilots-2d3e88d-20261006.tar.gz.005.csv](v-type-idiom-pilots-2d3e88d-20261006.tar.gz.005.csv), [v-type-idiom-pilots-2d3e88d-20261006.tar.gz.006.csv](v-type-idiom-pilots-2d3e88d-20261006.tar.gz.006.csv).
