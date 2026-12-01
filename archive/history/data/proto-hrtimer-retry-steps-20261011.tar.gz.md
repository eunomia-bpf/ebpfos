# proto-hrtimer-retry-steps-20261011.tar.gz

Recorded 2026-10-10 from `results/proto-hrtimer-retry-steps-20261011.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/hrtimer-retry-steps/README.md](../../../experiments/proto/archive/loops/hrtimer-retry-steps/README.md):

> Analysis, cases, shapes,
> summary, guest.
> Raw: `results/proto-hrtimer-retry-steps-20261011/`, compressed and retained.
> An initial 120-case run passed but inlined the step; the final run forces
> separate functions and reproduces those counters. Both remain in the CSVs.
> No BPF load, product change, whole-image batch, timing study or concurrent
> timer-writer/lifetime proof.

Recorded command/input/tool observations:

- `proto-hrtimer-retry-steps-20261011/separate/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-hrtimer-retry-steps-20261011/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-hrtimer-retry-steps-20261011/publication-analysis.md.gz`: source. No failed guest or host build was discarded. The expected out-of-tree
- `proto-hrtimer-retry-steps-20261011/publication-lesson.md.gz`: The 2026-10-02 [char large-read record](../history/toolchain-before-end-state/retired-takeover/experiments/modules/char/large-read-summary.md), raw `results/m3-char-large-boundary-20261002/`, records a 65,536-byte zero read returning 16,384 under a four-page lowering budget. Sixteen quanta repaired that tested case without raising verifier limits. A 131,072-byte request still returned 65,536 versus native’s full result and intentionally failed. These native-route experiments were later retired.
- `proto-hrtimer-retry-steps-20261011/publication-analysis.md.gz`: processed instructions, seven states and a stock infinite-loop rejection.
- `proto-hrtimer-retry-steps-20261011/publication-analysis.md.gz`: verdict is not rerun or credited as a new result here.
- `proto-hrtimer-retry-steps-20261011/publication-analysis.md.gz`: A true result returns immediately.
- `proto-hrtimer-retry-steps-20261011/native/kernel.log.gz`: [    1.448922] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-hrtimer-retry-steps-20261011/native/kernel.log.gz`: [    1.567419] PX_TIMER_RESULT cases=120 failures=0 cap_false_negatives=59 state_bytes=24 phase_offset=276 base_offset=264 seq_offset=272
- `proto-hrtimer-retry-steps-20261011/native/kernel.log.gz`: [    1.567920] busybox (73) used greatest stack depth: 13504 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 54 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-hrtimer-retry-steps-20261011/publication-shapes.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-hrtimer-retry-steps-20261011/publication-summary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-hrtimer-retry-steps-20261011/publication-guest.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-hrtimer-retry-steps-20261011.tar.gz.001.csv](proto-hrtimer-retry-steps-20261011.tar.gz.001.csv).
