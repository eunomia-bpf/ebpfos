# pp-three-policy-20261016-01

Recorded 2026-10-10 from `results/pp-three-policy-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/three-policy-analysis.md](../../archive/experiments/pp-process-versions/three-policy-analysis.md):

> Two BusyBox process groups now race ordinary Linux `mprotect` callers against
> updates among deny, allow and 64-KiB-aligned split policies, including the
> policy admitted after both groups started. Four caller threads run with their
> processes' UID/GID1000 and empty capability/group sets. Separate native and
> compiled four-CPU, 2-GB KVM guests pass with the same saved kernel image.
> Raw commands, exact sources/binaries, verifier/JIT output and guest logs:
> `results/pp-three-policy-20261016-01/`.

Recorded command/input/tool observations:

- `pp-three-policy-20261016-01/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `pp-three-policy-20261016-01/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `pp-three-policy-20261016-01/report-missing-comparison.log.gz`: FileNotFoundError: [Errno 2] No such file or directory: 'results/pp-three-policy-20261016-01/call-prefix-comparison.json.gz'
- `pp-three-policy-20261016-01/report-missing-comparison.log.gz`: subprocess.CalledProcessError: Command '['/usr/bin/python3', '/workspaces/repository/archive/experiments/pp-process-versions/rebind_report.py', '--run', 'results/pp-three-policy-20261016-01', '--out', 'archive/experiments/pp-process-versions/three-policy-data', '--additional-views', '3', '--image-run', 'results/pp-aligned-image-20261016-01']' returned non-zero exit status 1.
- `pp-three-policy-20261016-01/report-missing-comparison.log.gz`: subprocess.CalledProcessError: Command '['/usr/bin/python3', '/workspaces/repository/archive/experiments/pp-process-versions/aligned_report.py', '--run', 'results/pp-three-policy-20261016-01', '--out', 'archive/experiments/pp-process-versions/three-policy-data', '--image-run', 'results/pp-aligned-image-20261016-01', '--late-views']' returned non-zero exit status 1.
- `pp-three-policy-20261016-01/compiled/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `pp-three-policy-20261016-01/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `pp-three-policy-20261016-01/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 167 regular files and read 61 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-three-policy-20261016-01/compiled/rebind.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-three-policy-20261016-01/compiled/rebind.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-three-policy-20261016-01/compiled/manager-57.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-three-policy-20261016-01/compiled/cases.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-three-policy-20261016-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-three-policy-20261016-01/compiled/shared.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-three-policy-20261016-01/compiled/shared.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-three-policy-20261016-01/compiled/file-cases.csv.gz: some rows disagree with the table header; the CSV records the extent

26 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [pp-three-policy-20261016-01.001.csv](pp-three-policy-20261016-01.001.csv).
