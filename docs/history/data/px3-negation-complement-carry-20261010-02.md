# px3-negation-complement-carry-20261010-02

Recorded 2026-10-10 from `results/px3-negation-complement-carry-20261010-02`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/negation-complement-carry/README.md](../../../experiments/proto/negation-complement-carry/README.md):

> **Evidence.** This README analyzes both retained runs:
> `results/px3-negation-complement-carry-20261010-01/` is a host build diagnostic:
> my source edit retained an obsolete macro body and GCC rejected it before
> KVM. Its CSV contains 18 compiler notices and one build error; compressed
> original source, runner, build inputs/log and audit remain available.
> `results/px3-negation-complement-carry-20261010-02/` contains the completed
> KVM execution. Initial CSV extraction omitted four literal setup fields
> from its schema and failed after the guest passed. The corrected runner
> re-extracted the original archive without another guest. Its original
> runner and exact extraction notice are compressed, and the notice is in
> the CSV. Module/disassembly, console/archive, commands, configuration,
> compiler facts and independent audit are retained as compressed raw.

Recorded command/input/tool observations:

- `px3-negation-complement-carry-20261010-02/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-negation-complement-carry-20261010-02/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-negation-complement-carry-20261010-02/extract-notice.txt.gz`: CSV extraction initially failed: ValueError: dict contains fields not in fieldnames: 'modes', 'trials', 'forms', 'widths'
- `px3-negation-complement-carry-20261010-02/audit-summary.json.gz`: totals.failures=0
- `px3-negation-complement-carry-20261010-02/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-negation-complement-carry-20261010-02/audit-summary.json.gz`: totals.cases=128
- `px3-negation-complement-carry-20261010-02/guest-logs.tar.gz:kernel.log`: [    2.289452] PX3_NEG_TAIL context=1 width=64 mode=7 trial=1 value_errors=0 flag_errors=0 receiver_errors=0 elapsed_ns=40 ordinary_elapsed_ns=40 wait_ns=529310 context_errors=0 timeout=0
- `px3-negation-complement-carry-20261010-02/guest-logs.tar.gz:kernel.log`: [    2.289454] PX3_NEG_RESULT cases=128 interrupts=64 values_equal=128 cf_differences=128 af_differences=128 receiver_differences=128 failures=0
- `px3-negation-complement-carry-20261010-02/guest-logs.tar.gz:kernel.log`: [    2.290058] busybox (73) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 16 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-negation-complement-carry-20261010-02.001.csv](px3-negation-complement-carry-20261010-02.001.csv).
