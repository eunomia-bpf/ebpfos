# u-pointer-kfunc-20261004.tar.gz

Recorded 2026-10-10 from `results/u-pointer-kfunc-20261004.tar.gz`. Run date 2026-10-04 (name); workstream U; stored allocation 1,953,792 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/CUT-TYPED-REGISTRATION.md](../../archive/experiments/u-imports/CUT-TYPED-REGISTRATION.md):

> Raw generation reports, kernel builds, focused and full guest logs, and
> the new decision table: `results/u-pointer-kfunc-20261004/`. The old
> comparison is `results/u-provider-tail-20261004/`. The latest separate
> composed run remains 23 substituted / 20 exercised, with no composed
> rerun or runtime `D_L` measurement on this image. Synthetic-entry
> admission is not live execution; arena isolation is not verification.

Recorded command/input/tool observations:

- `u-pointer-kfunc-20261004/full-guest/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct  4 11:32:09 UTC 2026
- `u-pointer-kfunc-20261004/full-guest/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct  4 11:32:09 UTC 2026
- `u-pointer-kfunc-20261004/full-guest/guest-3/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct  4 11:32:09 UTC 2026

Observed results (source statements, including failed attempts):

- `u-pointer-kfunc-20261004/focused-cut/coverage.tsv`: counts.first_failure.verifier_pointer_type=4
- `u-pointer-kfunc-20261004/focused-cut/coverage.tsv`: counts.first_failure.verifier_reject=1
- `u-pointer-kfunc-20261004/focused-cut/coverage.tsv`: rows=5
- `u-pointer-kfunc-20261004/current-priority-report.tsv`: outcomes[1350].status=missing_pointer_tags
- `u-pointer-kfunc-20261004/current-priority-report.tsv`: outcomes[1351].status=missing_pointer_tags
- `u-pointer-kfunc-20261004/pinned-priority-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#3)

The extract contains 25,941 observation/field/table rows from 18 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 85 regular files and read 75 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [u-pointer-kfunc-20261004.tar.gz.001.csv](u-pointer-kfunc-20261004.tar.gz.001.csv), [u-pointer-kfunc-20261004.tar.gz.002.csv](u-pointer-kfunc-20261004.tar.gz.002.csv), [u-pointer-kfunc-20261004.tar.gz.003.csv](u-pointer-kfunc-20261004.tar.gz.003.csv).
