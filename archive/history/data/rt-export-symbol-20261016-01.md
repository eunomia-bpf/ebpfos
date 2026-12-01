# rt-export-symbol-20261016-01

Recorded 2026-10-10 from `results/rt-export-symbol-20261016-01`. Run date 2026-10-16 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/rt-live/export-symbol-analysis.md](../../../experiments/rt-live/export-symbol-analysis.md):

> Raw: `results/rt-export-symbol-20261016-01/`. Six owned four-vCPU/2GB KVM
> boots comprise separate native, full normal/forced-failure runs, an old
> controller on the same new image, and two focused negative controls. Both full
> compiled arms freshly admit267 original graphs, retain267 together and
> restore267 through two journals of234+33. The valid reordered update has
> first/second IDs2/63 and different actual JIT targets. The old controller
> still refuses it `-95` and retains its first graph. The new controller accepts
> it in both normal and forced-failure arms. Arms,
> old controller,
> progress, journals.

Recorded command/input/tool observations:

- `rt-export-symbol-20261016-01/cold-abi/kvm/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `rt-export-symbol-20261016-01/cold-abi-btf-name-refusal/kvm/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `rt-export-symbol-20261016-01/kvm/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-export-symbol-20261016-01/btf-comparison.json.gz`: initial_full_BTF_equality_assertion_failed=true
- `rt-export-symbol-20261016-01/cold-abi/kvm/compiled/summary.json.gz`: load_failures=0
- `rt-export-symbol-20261016-01/baseline.json.gz`: [0].status=emitted
- `rt-export-symbol-20261016-01/baseline.json.gz`: [0].site.status=prepared
- `rt-export-symbol-20261016-01/baseline.json.gz`: [1].status=emitted
- `rt-export-symbol-20261016-01/control/kvm/compiled/summary.json.gz`: offered_cold_failures=1
- `rt-export-symbol-20261016-01/control/kvm/compiled/summary.json.gz`: errors=0
- `rt-export-symbol-20261016-01/control/kvm/compiled/summary.json.gz`: injected_failure=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7,933 regular files and read 4,066 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-export-symbol-20261016-01/controller-build.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-export-symbol-20261016-01/cold-abi/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-export-symbol-20261016-01/cold-abi/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-export-symbol-20261016-01/cold-abi/kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-export-symbol-20261016-01/cold-abi-btf-name-refusal/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-export-symbol-20261016-01/cold-abi-btf-name-refusal/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-export-symbol-20261016-01/cold-abi-btf-name-refusal/kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-export-symbol-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

19 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-export-symbol-20261016-01.001.csv](rt-export-symbol-20261016-01.001.csv), [rt-export-symbol-20261016-01.002.csv](rt-export-symbol-20261016-01.002.csv), [rt-export-symbol-20261016-01.003.csv](rt-export-symbol-20261016-01.003.csv), [rt-export-symbol-20261016-01.004.csv](rt-export-symbol-20261016-01.004.csv), [rt-export-symbol-20261016-01.005.csv](rt-export-symbol-20261016-01.005.csv), [rt-export-symbol-20261016-01.006.csv](rt-export-symbol-20261016-01.006.csv), [rt-export-symbol-20261016-01.007.csv](rt-export-symbol-20261016-01.007.csv), [rt-export-symbol-20261016-01.008.csv](rt-export-symbol-20261016-01.008.csv), [rt-export-symbol-20261016-01.009.csv](rt-export-symbol-20261016-01.009.csv), [rt-export-symbol-20261016-01.010.csv](rt-export-symbol-20261016-01.010.csv), [rt-export-symbol-20261016-01.011.csv](rt-export-symbol-20261016-01.011.csv), [rt-export-symbol-20261016-01.012.csv](rt-export-symbol-20261016-01.012.csv), [rt-export-symbol-20261016-01.013.csv](rt-export-symbol-20261016-01.013.csv).
