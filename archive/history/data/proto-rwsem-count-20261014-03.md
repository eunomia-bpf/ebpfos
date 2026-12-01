# proto-rwsem-count-20261014-03

Recorded 2026-10-10 from `results/proto-rwsem-count-20261014-03`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/rwsem-count-acquisition-steps/README.md](../../../experiments/proto/archive/native-abi/rwsem-count-acquisition-steps/README.md):

> ```sh
> python3 experiments/proto/archive/native-abi/rwsem-count-acquisition-steps/run.py --out results/<fresh>
> python3 experiments/proto/archive/native-abi/rwsem-count-acquisition-steps/extract.py --raw results/<fresh>
> # Historical cleanup comparison:
> python3 experiments/proto/archive/native-abi/rwsem-count-acquisition-steps/compare.py --before results/proto-rwsem-count-20261014-02 --after results/proto-rwsem-count-20261014-03
> ```

Recorded command/input/tool observations:

- `proto-rwsem-count-20261014-03/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-rwsem-count-20261014-03/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-rwsem-count-20261014-03/ir-16.log.gz`: !34 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-rwsem-count-20261014-03/outline-region.log.gz`: region,initial_count_read;retry_exchange;failed_observation_mask,blocks,3,original_success,down_read_trylock.bb.3,original_failure,down_read_trylock.bb.4
- `proto-rwsem-count-20261014-03/report.log.gz`: {"compiled_comparisons": 2304, "coverage": {"compiled_variant16_events": 33714, "compiled_variant16_pending": 216, "compiled_variant16_pending_max": 1, "compiled_variant1_events": 33714, "compiled_variant1_pending": 5994, "compiled_variant1_pending_max": 31, "native_attempts": 6642, "native_backedges": 5994, "native_events": 33714, "native_failed_blocked_exits": 270, "native_failed_observation_blocks": 270, "native_failed_observation_sets_high": 135, "native_initial_blocked_exits": 504, "native_originals": 1152, "native_source_writes": 378, "native_staged_writes": 6264, "native_successful_high_bit_results": 30, "native_successful_lo
- `proto-rwsem-count-20261014-03/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-rwsem-count-20261014-03/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-rwsem-count-20261014-03/ir-16.log.gz`: !47 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-rwsem-count-20261014-03/compiled/16-verifier.log.gz`: processed 440 insns (limit 1000000) max_states_per_insn 1 total_states 39 peak_states 39 mark_read 0
- `proto-rwsem-count-20261014-03/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `proto-rwsem-count-20261014-03/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 90 regular files and read 55 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-rwsem-count-20261014-03/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-rwsem-count-20261014-03/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-rwsem-count-20261014-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-rwsem-count-20261014-03/compiled/pending.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-rwsem-count-20261014-03.001.csv](proto-rwsem-count-20261014-03.001.csv).
