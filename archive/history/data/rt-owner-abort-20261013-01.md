# rt-owner-abort-20261013-01

Recorded 2026-10-10 from `results/rt-owner-abort-20261013-01`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/workload-fixture-id-result-collision.md](../../../docs/lessons/workload-fixture-id-result-collision.md):

> The RT owner-abort analysis/CSVs
> loads a rejected candidate and its fresh retry in the same trial and version
> slot. Both wrote `owner-code-<trial>-<slot>-verifier.log`. The first primary
> native/eBPF pair completed correctly, with seventeen distinct program IDs and
> matching state histories, but retained only nine owner load logs per guest.
> Eight earlier admission logs were overwritten and remain unavailable; later
> success logs do not reconstruct them. Raw:
> `results/rt-owner-abort-20261013-01/`.

Recorded command/input/tool observations:

- `rt-owner-abort-20261013-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !633, globals: !4363, splitDebugInlining: false, nameTableKind: None)
- `rt-owner-abort-20261013-01/entry2-ir.log.gz`: !4386 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-owner-abort-20261013-01/owner2-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !843, globals: !2105, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-owner-abort-20261013-01/entry2-ir.log.gz`: !77 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-owner-abort-20261013-01/entry2-ir.log.gz`: !78 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-owner-abort-20261013-01/manager2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-owner-abort-20261013-01/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-owner-abort-20261013-01/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-owner-abort-20261013-01/work/manager2-idioms.bc", "-o", "/workspaces/repository/results/rt-owner-abort-20261013-01/work/manager2-assembly.bc"], "rc": 0}
- `rt-owner-abort-20261013-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-owner-abort-20261013-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-owner-abort-20261013-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-owner-abort-20261013-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-owner-abort-20261013-01/owner2-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-owner-abort-20261013-01/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-owner-abort-20261013-01/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-owner-abort-20261013-01/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-owner-abort-20261013-01/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-owner-abort-20261013-01/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-owner-abort-20261013-01/work/compiler/loop-counts.so
- `rt-owner-abort-20261013-01/native/owner-reply-timings.csv.gz`: numeric.elapsed_ns.sum=248656563.0
- `rt-owner-abort-20261013-01/native/child-7-verifier.log.gz`: stack depth 24+0+0
- `rt-owner-abort-20261013-01/native/child-7-verifier.log.gz`: processed 359 insns (limit 1000000) max_states_per_insn 0 total_states 9 peak_states 9 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 484 regular files and read 379 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-owner-abort-20261013-01/compiled/reference-handover.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owner-abort-20261013-01/compiled/parking-owner-frames.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owner-abort-20261013-01/compiled/runtime-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owner-abort-20261013-01/compiled/reference-handover-meta.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owner-abort-20261013-01/compiled/parking-owner-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owner-abort-20261013-01/compiled/parking-owner.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owner-abort-20261013-01/compiled/owner-handover-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owner-abort-20261013-01/compiled/storage-meta.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

104 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-owner-abort-20261013-01.001.csv](rt-owner-abort-20261013-01.001.csv), [rt-owner-abort-20261013-01.002.csv](rt-owner-abort-20261013-01.002.csv), [rt-owner-abort-20261013-01.003.csv](rt-owner-abort-20261013-01.003.csv), [rt-owner-abort-20261013-01.004.csv](rt-owner-abort-20261013-01.004.csv), [rt-owner-abort-20261013-01.005.csv](rt-owner-abort-20261013-01.005.csv), [rt-owner-abort-20261013-01.006.csv](rt-owner-abort-20261013-01.006.csv), [rt-owner-abort-20261013-01.007.csv](rt-owner-abort-20261013-01.007.csv).
