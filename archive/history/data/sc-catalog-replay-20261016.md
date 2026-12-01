# sc-catalog-replay-20261016

Recorded 2026-10-10 from `results/sc-catalog-replay-20261016`. Run date 2026-10-16 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/CATALOG-REPLAY-20261016.md](../../archive/experiments/sc-static-calls/CATALOG-REPLAY-20261016.md):

> Members, 90 targets, effect refusals, counts, checks, inputs. Raw`results/sc-catalog-replay-20261016/`; scratch`.build/sc-catalog-replay-20261016/`. LLVM18.1.3; producer/source pin6f550f37b, kernel metadata c863c7c01. The host reader's failed string-prefix/all90 expectations are retained; decoded records and real boundary effects determine the accepted result. CORE reach columns are historical, overlapping reach counts, not newly cleared barriers.

Recorded command/input/tool observations:

- `sc-catalog-replay-20261016/catalog/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `sc-catalog-replay-20261016/readback-first-return.json.gz`: error=AssertionError: new['strings'].startswith(old['strings'])
- `sc-catalog-replay-20261016/catalog/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `sc-catalog-replay-20261016/scheduler-requests.json.gz`: checked_status=true
- `sc-catalog-replay-20261016/catalog-serial.log.gz`: PROTO_RESULTS_BEGIN
- `sc-catalog-replay-20261016/native-link/linux-zoffset-symbols.log.gz`: 0000000000337870 t error
- `sc-catalog-replay-20261016/catalog/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 62 regular files and read 48 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-catalog-replay-20261016/inputs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sc-catalog-replay-20261016/catalog/target-addresses.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-catalog-replay-20261016.001.csv](sc-catalog-replay-20261016.001.csv).
