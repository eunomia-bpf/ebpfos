# px3-xsaveopt-header-edits-20261010-01

Recorded 2026-10-10 from `results/px3-xsaveopt-header-edits-20261010-01`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/xsaveopt-destination-depends-on-restore-history.md](../../../docs/lessons/xsaveopt-destination-depends-on-restore-history.md):

> The saved-header control
> and its analysis/CSV
> cite `results/px3-xsaveopt-header-edits-20261010-01/`: one four-vCPU AMD/KVM
> guest, 288 pairs / 576 studied saves, zero state/register/flag/context failures.
> Every case records the valid seed header before overwriting saved vector
> slots and editing memory metadata. No vector write or restore follows those
> edits before the studied saves; altered images are never restored again.

Recorded command/input/tool observations:

- `px3-xsaveopt-header-edits-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-xsaveopt-header-edits-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-xsaveopt-header-edits-20261010-01/audit.json.gz`: failures=0
- `px3-xsaveopt-header-edits-20261010-01/guest-logs.tar.gz:kernel.log`: [    1.978383] PX3_SAVE_EDIT_RESULT cases=288 save_instructions=576 failures=0
- `px3-xsaveopt-header-edits-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-xsaveopt-header-edits-20261010-01/guest-logs.tar.gz:cpu.log`: bugs		: sysret_ss_attrs spectre_v1 spectre_v2 spec_store_bypass retbleed smt_rsb ibpb_no_ret spectre_v2_user
- `px3-xsaveopt-header-edits-20261010-01/guest-logs.tar.gz:kernel.log`: [    1.629358] busybox (71) used greatest stack depth: 13808 bytes left
- `px3-xsaveopt-header-edits-20261010-01/guest-logs.tar.gz:kernel.log`: [    1.980024] busybox (74) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 16 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [px3-xsaveopt-header-edits-20261010-01.001.csv](px3-xsaveopt-header-edits-20261010-01.001.csv).
