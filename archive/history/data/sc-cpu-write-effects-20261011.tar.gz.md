# sc-cpu-write-effects-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-cpu-write-effects-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/CPU-WRITE-EFFECTS-20261011.md](../../archive/experiments/sc-static-calls/CPU-WRITE-EFFECTS-20261011.md):

> Key CSV. Raw
> `results/sc-cpu-write-effects-20261011/`, compressed after publication to
> `results/sc-cpu-write-effects-20261011.tar.gz`, retains the frozen source pair,
> query, paired JSON, comparison, identities, commands and compiler-suite logs.
> The first pair included unfinished foreign footprint extensions (43 sites);
> the final pair uses committed headers (42). Initial cache-diagnostic failure
> and interrupted suite are retained; passing retries determine final results.
> WK admission/closure counts and native/eBPF differential remain pending.

Recorded command/input/tool observations:

- `sc-cpu-write-effects-20261011/static-controls/registration-base-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/tmp/sc-percpu-write-work/candidate.so -passes=ebpfos-static-call-bind,verify /tmp/sc-percpu-write-work/static-controls/registration-base-lowered.bc -disable-output
- `sc-cpu-write-effects-20261011/static-controls/registration-registration_atomic_tp-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/tmp/sc-percpu-write-work/candidate.so -passes=ebpfos-static-call-bind,verify /tmp/sc-percpu-write-work/static-controls/registration-registration_atomic_tp-lowered.bc -disable-output
- `sc-cpu-write-effects-20261011/static-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/tmp/sc-percpu-write-work/candidate.so -passes=ebpfos-static-call-bind,verify /tmp/sc-percpu-write-work/static-controls/lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-cpu-write-effects-20261011/static-controls/registration-base-selection.log`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-cpu-write-effects-20261011/static-controls/registration-registration_atomic_tp-selection.log`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-cpu-write-effects-20261011/controls-normalized.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-cpu-write-effects-20261011/controls-normalized.log`: record_instance_wrap_controls unbounded=0 unbounded_scope=0 inbounds_unbounded=0 narrow_data=1 power_data=1 power_callback_data=0 power_callback_scope=1 wrapped_callback_data=0 wrapped_callback_scope=1
- `sc-cpu-write-effects-20261011/controls-normalized.log`: identity_phi_container_effects_and_refusals=pass
- `sc-cpu-write-effects-20261011/verdicts.json`: native_pass_groups=47
- `sc-cpu-write-effects-20261011/verdicts.json`: static_pass_groups=11
- `sc-cpu-write-effects-20261011/verdicts.json`: indirect_pass_groups=51

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,891 regular files and read 386 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-cpu-write-effects-20261011/baseline/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-cpu-write-effects-20261011/baseline/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-cpu-write-effects-20261011/candidate/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-cpu-write-effects-20261011/candidate/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-cpu-write-effects-20261011.tar.gz.001.csv](sc-cpu-write-effects-20261011.tar.gz.001.csv), [sc-cpu-write-effects-20261011.tar.gz.002.csv](sc-cpu-write-effects-20261011.tar.gz.002.csv), [sc-cpu-write-effects-20261011.tar.gz.003.csv](sc-cpu-write-effects-20261011.tar.gz.003.csv), [sc-cpu-write-effects-20261011.tar.gz.004.csv](sc-cpu-write-effects-20261011.tar.gz.004.csv), [sc-cpu-write-effects-20261011.tar.gz.005.csv](sc-cpu-write-effects-20261011.tar.gz.005.csv), [sc-cpu-write-effects-20261011.tar.gz.006.csv](sc-cpu-write-effects-20261011.tar.gz.006.csv), [sc-cpu-write-effects-20261011.tar.gz.007.csv](sc-cpu-write-effects-20261011.tar.gz.007.csv), [sc-cpu-write-effects-20261011.tar.gz.008.csv](sc-cpu-write-effects-20261011.tar.gz.008.csv), [sc-cpu-write-effects-20261011.tar.gz.009.csv](sc-cpu-write-effects-20261011.tar.gz.009.csv), [sc-cpu-write-effects-20261011.tar.gz.010.csv](sc-cpu-write-effects-20261011.tar.gz.010.csv), [sc-cpu-write-effects-20261011.tar.gz.011.csv](sc-cpu-write-effects-20261011.tar.gz.011.csv), [sc-cpu-write-effects-20261011.tar.gz.012.csv](sc-cpu-write-effects-20261011.tar.gz.012.csv), [sc-cpu-write-effects-20261011.tar.gz.013.csv](sc-cpu-write-effects-20261011.tar.gz.013.csv), [sc-cpu-write-effects-20261011.tar.gz.014.csv](sc-cpu-write-effects-20261011.tar.gz.014.csv), [sc-cpu-write-effects-20261011.tar.gz.015.csv](sc-cpu-write-effects-20261011.tar.gz.015.csv), [sc-cpu-write-effects-20261011.tar.gz.016.csv](sc-cpu-write-effects-20261011.tar.gz.016.csv), [sc-cpu-write-effects-20261011.tar.gz.017.csv](sc-cpu-write-effects-20261011.tar.gz.017.csv), [sc-cpu-write-effects-20261011.tar.gz.018.csv](sc-cpu-write-effects-20261011.tar.gz.018.csv), [sc-cpu-write-effects-20261011.tar.gz.019.csv](sc-cpu-write-effects-20261011.tar.gz.019.csv), [sc-cpu-write-effects-20261011.tar.gz.020.csv](sc-cpu-write-effects-20261011.tar.gz.020.csv), [sc-cpu-write-effects-20261011.tar.gz.021.csv](sc-cpu-write-effects-20261011.tar.gz.021.csv).
