# sc-discard-addressability-20261013

Recorded 2026-10-10 from `results/sc-discard-addressability-20261013`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/DISCARDED-ADDRESSABILITY-20261013.md](../../archive/experiments/sc-static-calls/DISCARDED-ADDRESSABILITY-20261013.md):

> Cleanup requires linked ELF discard and complete source uses. Runtime loads, stores, escapes and real callbacks retain their obligations. The canonical query materializes only five bodies and deliberately removes nothing from its partial module. Two positive objects retain FUNC BTF and direct call relocations. Raw: `results/sc-discard-addressability-20261013/` (compressed); key CSV. No full compiler round, guest or canonical copy.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-discard-addressability-20261013/publish-import-failure.log.gz`: ImportError: dynamic module does not define module export function (PyInit_types)
- `sc-discard-addressability-20261013/csv-whitespace-failure.log.gz`: +wk feedback,__irq_msi_compose_msg,not_checked,not_checked,libbpf: failed to find BTF for extern 'native_apic_mem_eoi': -2
- `sc-discard-addressability-20261013/publish-import-fixed.log.gz`: isolated standard-library import PASS
- `sc-discard-addressability-20261013/parent-publication.json.gz`: content_sha256.tools/componentizer/btf_type_pass.cpp=bfb85cbe3a0a1465de19ba1669c6351020dbbfefe50b91b482845e8bb2cd5c79
- `sc-discard-addressability-20261013/csv-whitespace-failure.log.gz`: +wk feedback,irq_affinity_setup,not_checked,admitted,body admitted; closure still incomplete
- `sc-discard-addressability-20261013/csv-whitespace-failure.log.gz`: +wk feedback,x86_vector_select,not_checked,not_checked,libbpf: failed to find BTF for extern 'x86_fwspec_is_ioapic' [19] section: -2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 8 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-discard-addressability-20261013.001.csv](sc-discard-addressability-20261013.001.csv).
