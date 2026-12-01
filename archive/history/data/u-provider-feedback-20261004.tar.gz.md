# u-provider-feedback-20261004.tar.gz

Recorded 2026-10-10 from `results/u-provider-feedback-20261004.tar.gz`. Run date 2026-10-04 (name); workstream U; stored allocation 13,434,880 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/PROVIDER-FEEDBACK.md](../../archive/experiments/u-imports/PROVIDER-FEEDBACK.md):

> Raw targeted compile, focused guest failures, binding tables and full KVM
> reload: `results/u-provider-feedback-20261004/`. All nine four-vCPU batches
> exited 0 and completed their case markers; 649 loads were rejected. The
> first barriers remain 120 static-map linkage, 112 missing extern BTF and
> 108 invalid map FD, followed by 87 denied native kfunc imports. The guest
> uses matching image SHA-256
> `c6bd1e7993ab1808310c0ecbf0e6808dc64b66d1489ab461e1a00e4508f39eb8`
> and frozen libbpf SHA-256
> `a4b7a53989d2d236ba5f45fc6f44c77de1ae4f617d320b75712e380b5f37c092`.
> The 223 admitted objects contain 1,077 static native dispatch sites. No
> composed BusyBox execution or runtime `D_L` was rerun; the latest separate
> composed route remains 23 substituted / 20 exercised. Synthetic-entry
> admission is not live execution; arena compatibility provides isolation,
> not verification.

Recorded command/input/tool observations:

- `u-provider-feedback-20261004/round2/work/13656/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-provider-feedback-20261004/round2/work/13656/optimized.bc -o /workspaces/repository/results/u-provider-feedback-20261004/round2/objects/13656.o
- `u-provider-feedback-20261004/round2-guest/guest-0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct  4 11:32:09 UTC 2026
- `u-provider-feedback-20261004/round1-guest/guest-0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct  4 11:32:09 UTC 2026

Observed results (source statements, including failed attempts):

- `u-provider-feedback-20261004/selected/coverage.tsv`: counts.first_failure.unresolved_external_btf=111
- `u-provider-feedback-20261004/selected/coverage.tsv`: counts.first_failure.unmapped_x86_operation=93
- `u-provider-feedback-20261004/selected/coverage.tsv`: rows=1031
- `u-provider-feedback-20261004/round1/native-btf-functions.txt`: trace_raw_output_percpu_alloc_percpu_fail
- `u-provider-feedback-20261004/round1/native-btf-functions.txt`: tracefs_failed_creating
- `u-provider-feedback-20261004/round1/native-btf-functions.txt`: tty_ldisc_failto

The extract contains 40,040 observation/field/table rows from 41 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 570 regular files and read 480 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [u-provider-feedback-20261004.tar.gz.001.csv](u-provider-feedback-20261004.tar.gz.001.csv), [u-provider-feedback-20261004.tar.gz.002.csv](u-provider-feedback-20261004.tar.gz.002.csv), [u-provider-feedback-20261004.tar.gz.003.csv](u-provider-feedback-20261004.tar.gz.003.csv), [u-provider-feedback-20261004.tar.gz.004.csv](u-provider-feedback-20261004.tar.gz.004.csv), [u-provider-feedback-20261004.tar.gz.005.csv](u-provider-feedback-20261004.tar.gz.005.csv).
