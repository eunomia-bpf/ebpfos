# p-native-constant-frames-20261013

Recorded 2026-10-10 from `results/p-native-constant-frames-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/constant-native-frames-20261013.md](../../../experiments/p-asm-files/constant-native-frames-20261013.md):

> # Constant native-frame arguments
>
> Raw: `results/p-native-constant-frames-20261013/` (compressed).
> Key data, callers,
> paired observations.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Specialize original native effect frames to constant arguments; preserve discarded effects | WK pending; 94 additional imports across 58 callers, no previously restored call-count loss | 4,096 separate-native observations match after three constant faulting writes and a discarded faulting read per case; 71 host groups pass |

Recorded command/input/tool observations:

- `p-native-constant-frames-20261013/family-readback.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !31, splitDebugInlining: false, nameTableKind: None)
- `p-native-constant-frames-20261013/family-readback.log.gz`: !57 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `p-native-constant-frames-20261013/oracle/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-constant-frames-20261013/host-tests-complete.log.gz`: configured_count_mismatched_refusal PASS
- `p-native-constant-frames-20261013/host-tests.log.gz`: AssertionError: ('missing_result_use', '')
- `p-native-constant-frames-20261013/compiled.guest.json.gz`: elapsed_seconds=7.535563821904361
- `p-native-constant-frames-20261013/host-tests-complete.log.gz`: native_inline_exact_graph_source_identity_outer_body_relocation_noop_idempotence PASS
- `p-native-constant-frames-20261013/host-tests-complete.log.gz`: native_inline_opcode_refusal PASS
- `p-native-constant-frames-20261013/compiled/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-native-constant-frames-20261013/compiled/kernel.log.gz`: unchecked MSR access error: WRMSR to 0xdeadbeef (tried to write 0x0000000000000000) at rIP: 0xffffffff813a1270 (__wrmsrq+0x10/0x20)
- `p-native-constant-frames-20261013/compiled/kernel.log.gz`: unchecked MSR access error: RDMSR from 0xdeadbeef at rIP: 0xffffffff813a1296 (__rdmsr+0x6/0x10)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 92 regular files and read 40 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-constant-frames-20261013.001.csv](p-native-constant-frames-20261013.001.csv).
