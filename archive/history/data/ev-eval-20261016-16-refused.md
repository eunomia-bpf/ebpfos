# ev-eval-20261016-16-refused

Recorded 2026-10-10 from `results/ev-eval-20261016-16-refused`. Run date 2026-10-16 (name); workstream EV. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/eval/README.md](../../../experiments/eval/README.md):

> The first recipe omits the existing nullable-use pass and both new memory
> bodies refuse before publication. Only271 install and the controller detects
> failed residency; no memory-policy benefit is credited. Its raw output stays
> in `results/ev-eval-20261016-16-refused/`. Earlier host preparation failures and
> one CSV-reader format error are retained too. Exact configured headers, full
> IR, C sources, compiler identities, commands and executed bytes remain raw.
> Compilation recipe, code reader.

Recorded command/input/tool observations:

- `ev-eval-20261016-16-refused/ordinary/source-identity.txt.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `ev-eval-20261016-16-refused/ordinary/repeat-00/compiled-plain/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `ev-eval-20261016-16-refused/ordinary-orchestration.log`: RuntimeError: compiled-plain controller rc=1; inspect /workspaces/repository/results/ev-eval-20261016-16/ordinary/repeat-00/compiled-plain/controller.log.gz
- `ev-eval-20261016-16-refused/ordinary/repeat-00/compiled-plain/controller.log.gz`: libbpf: prog '__wk_load_component': BPF program load failed: -EACCES
- `ev-eval-20261016-16-refused/current-functions.json.gz`: [0].status=emitted
- `ev-eval-20261016-16-refused/current-functions.json.gz`: [0].site.status=prepared
- `ev-eval-20261016-16-refused/current-functions.json.gz`: [1].status=emitted
- `ev-eval-20261016-16-refused/revised/abi.json`: functions[0].status=compatible
- `ev-eval-20261016-16-refused/revised/functions.json`: [0].status=emitted
- `ev-eval-20261016-16-refused/revised/functions.json`: [0].site.status=prepared

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,728 regular files and read 623 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- ev-eval-20261016-16-refused/ordinary/repeat-00/compiled-plain/live-records-calls.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- ev-eval-20261016-16-refused/ordinary/repeat-00/compiled-plain/live-records.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- ev-eval-20261016-16-refused/ordinary/repeat-00/compiled-plain/switch.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- ev-eval-20261016-16-refused/ordinary/repeat-00/compiled-plain/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- ev-eval-20261016-16-refused/ordinary/repeat-00/compiled-plain/live-records-blocks.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- ev-eval-20261016-16-refused/ordinary/repeat-00/compiled-plain/checks.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- ev-eval-20261016-16-refused/ordinary/repeat-00/compiled-plain/heartbeat.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- ev-eval-20261016-16-refused/ordinary/repeat-00/compiled-plain/live-records-refusals.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

12 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [ev-eval-20261016-16-refused.001.csv](ev-eval-20261016-16-refused.001.csv), [ev-eval-20261016-16-refused.002.csv](ev-eval-20261016-16-refused.002.csv), [ev-eval-20261016-16-refused.003.csv](ev-eval-20261016-16-refused.003.csv), [ev-eval-20261016-16-refused.004.csv](ev-eval-20261016-16-refused.004.csv).
