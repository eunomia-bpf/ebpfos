# rt-atomic-stability-20261016-01

Recorded 2026-10-10 from `results/rt-atomic-stability-20261016-01`. Run date 2026-10-16 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/rt-live/atomic-stability-analysis.md](../../../experiments/rt-live/atomic-stability-analysis.md):

> Raw: `results/rt-atomic-stability-20261016-01/`. Three fresh owned four-vCPU/2GB
> KVM boots replay native Linux separately, positive switching and forced failure.
> Both compiled arms freshly load230 pairs, publish/update them in one journal,
> keep230 active together and restore230. There are zero load/cold/controller
> failures. All2,300 entry-byte checks pass. Arms,
> journals, bytes.
> The positive arm has28 complete BusyBox blocks including two at the230 cohort;
> forced failure has25 plus219 partial bytes; native has two. Every complete body
> equals native; partial output is not a completed block. Workload.
> The four previously refused candidates remain native and are not retried.

Recorded command/input/tool observations:

- `rt-atomic-stability-20261016-01/kvm/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `rt-atomic-stability-20261016-01/kvm/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `rt-atomic-stability-20261016-01/kvm/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-atomic-stability-20261016-01/doc-update-refusal.json.gz`: observed_failure=AssertionError before publisher: old Latest RT switch label absent after EV update
- `rt-atomic-stability-20261016-01/kvm/failure/summary.json.gz`: load_failures=0
- `rt-atomic-stability-20261016-01/baseline.json.gz`: [0].status=emitted
- `rt-atomic-stability-20261016-01/baseline.json.gz`: [0].site.status=prepared
- `rt-atomic-stability-20261016-01/kvm/native/summary.json.gz`: cold_failures=0
- `rt-atomic-stability-20261016-01/kvm/native/summary.json.gz`: errors=0
- `rt-atomic-stability-20261016-01/kvm/native/summary.json.gz`: injected_failure=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,896 regular files and read 989 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-atomic-stability-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-atomic-stability-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-atomic-stability-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-atomic-stability-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-atomic-stability-20261016-01/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-atomic-stability-20261016-01/kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-atomic-stability-20261016-01/kvm/native/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-atomic-stability-20261016-01/kvm/native/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-atomic-stability-20261016-01.001.csv](rt-atomic-stability-20261016-01.001.csv), [rt-atomic-stability-20261016-01.002.csv](rt-atomic-stability-20261016-01.002.csv), [rt-atomic-stability-20261016-01.003.csv](rt-atomic-stability-20261016-01.003.csv), [rt-atomic-stability-20261016-01.004.csv](rt-atomic-stability-20261016-01.004.csv), [rt-atomic-stability-20261016-01.005.csv](rt-atomic-stability-20261016-01.005.csv), [rt-atomic-stability-20261016-01.006.csv](rt-atomic-stability-20261016-01.006.csv).
