# sc-core-call-domains-20261014

Recorded 2026-10-10 from `results/sc-core-call-domains-20261014`. Run date 2026-10-14 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/CURRENT-CALL-GROUPS-20261014.md](../../archive/experiments/sc-static-calls/CURRENT-CALL-GROUPS-20261014.md):

> Raw sources, commands, outputs and audit: `results/sc-core-call-domains-20261014/evidence.tar.gz`.
> Queries use compiler source `078c88e65f36`, LLVM 18.1.3 and WK's prepared blob
> `4ba598f642f2` in place; these differ from the saved ranking stage. No canonical
> IR/BTF/image copies, full run, KVM load, execution or newly closed set. WK's next
> barrier table and closure-complete count remain the acceptance measurement.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-core-call-domains-20261014/source-pin.json.gz`: prior_reference.product_overlay.tools/componentizer/static_calls/pass.cpp=650add2b98c6514deb0389edc19e2b21e1685328f2aecedf77ba4756ad2cf3f6
- `sc-core-call-domains-20261014/audit.json.gz`: reverse_checks_passed=17
- `sc-core-call-domains-20261014/audit.json.gz`: module_executable_sections[0].counts.ENDBR64=1
- `sc-core-call-domains-20261014/audit.json.gz`: module_executable_sections[4].counts.may_store=1
- `sc-core-call-domains-20261014/audit.json.gz`: module_executable_sections[4].counts.unmodeled=2
- `sc-core-call-domains-20261014/audit.json.gz`: module_executable_sections[4].label_count=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 9 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-core-call-domains-20261014.001.csv](sc-core-call-domains-20261014.001.csv).
