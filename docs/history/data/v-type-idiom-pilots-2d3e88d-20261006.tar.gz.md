# v-type-idiom-pilots-2d3e88d-20261006.tar.gz

Recorded 2026-10-10 from `results/v-type-idiom-pilots-2d3e88d-20261006.tar.gz`. Run date 2026-10-06 (name); lane V; stored allocation 58,753,024 bytes.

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
- `v-type-idiom-pilots-2d3e88d-20261006/whole-0.log`: module_asm_call	trace_event_raw_event_percpu_alloc_percpu_fail	preempt_schedule_notrace_thunk	preempt_schedule_notrace_thunk
- `v-type-idiom-pilots-2d3e88d-20261006/whole-0.log`: module_asm_call	perf_trace_percpu_alloc_percpu_fail	preempt_schedule_notrace_thunk	preempt_schedule_notrace_thunk
- `v-type-idiom-pilots-2d3e88d-20261006/whole-0.log`: module_asm_call	input_pass_values	preempt_schedule_thunk	preempt_schedule_thunk

The extract contains 39,416 observation/field/table rows from 122 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,053 regular files and read 498 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-type-idiom-pilots-2d3e88d-20261006/artifacts/compiler/native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-type-idiom-pilots-2d3e88d-20261006/artifacts/native-runtime/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-type-idiom-pilots-2d3e88d-20261006/artifacts/native-runtime/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-type-idiom-pilots-2d3e88d-20261006/artifacts/native-runtime/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-type-idiom-pilots-2d3e88d-20261006/artifacts/native-runtime/native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-type-idiom-pilots-2d3e88d-20261006/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-type-idiom-pilots-2d3e88d-20261006/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-type-idiom-pilots-2d3e88d-20261006/tagged-build/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [v-type-idiom-pilots-2d3e88d-20261006.tar.gz.001.csv](v-type-idiom-pilots-2d3e88d-20261006.tar.gz.001.csv), [v-type-idiom-pilots-2d3e88d-20261006.tar.gz.002.csv](v-type-idiom-pilots-2d3e88d-20261006.tar.gz.002.csv), [v-type-idiom-pilots-2d3e88d-20261006.tar.gz.003.csv](v-type-idiom-pilots-2d3e88d-20261006.tar.gz.003.csv), [v-type-idiom-pilots-2d3e88d-20261006.tar.gz.004.csv](v-type-idiom-pilots-2d3e88d-20261006.tar.gz.004.csv), [v-type-idiom-pilots-2d3e88d-20261006.tar.gz.005.csv](v-type-idiom-pilots-2d3e88d-20261006.tar.gz.005.csv), [v-type-idiom-pilots-2d3e88d-20261006.tar.gz.006.csv](v-type-idiom-pilots-2d3e88d-20261006.tar.gz.006.csv).
