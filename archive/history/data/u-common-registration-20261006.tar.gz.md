# u-common-registration-20261006.tar.gz

Recorded 2026-10-10 from `results/u-common-registration-20261006.tar.gz`. Run date 2026-10-06 (name); workstream U; stored allocation 1,101,824 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/REGISTRATION-COMMON.md](../../archive/experiments/u-imports/REGISTRATION-COMMON.md):

> Raw guest loads, verifier logs, composition transcript and per-root report are
> in `results/u-tagged-fixed-20261006.tar.gz` and
> `results/u-common-registration-20261006.tar.gz`; the boot trace and ID
> diagnosis are in `results/u-kfunc-initcall-20261006.tar.gz`. No verifier limit
> was changed.

Recorded command/input/tool observations:

- `u-common-registration-20261006/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Tue Oct  6 11:08:05 UTC 2026
- `u-common-registration-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Tue Oct  6 11:08:05 UTC 2026
- `u-common-registration-20261006/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Tue Oct  6 11:08:05 UTC 2026

Observed results (source statements, including failed attempts):

- `u-common-registration-20261006/composed/guest-wire.log`: COMPOSED_RESULT substituted=21 exercised=20 compiled_calls=4858 fallbacks=0 first_divergence=-1
- `u-common-registration-20261006/composed/guest.log`: COMPOSED_RESULT substituted=21 exercised=20 compiled_calls=4858 fallbacks=0 first_divergence=-1
- `u-common-registration-20261006/guest-wire.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-common-registration-20261006/guest-wire.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-common-registration-20261006/composed/guest-wire.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-common-registration-20261006/build.tsv`: outcomes[978].reason=<inline asm>:1:2: error: invalid register/token name
- `u-common-registration-20261006/build.tsv`: outcomes[979].reason=
- `u-common-registration-20261006/build.tsv`: outcomes[980].reason=

The extract contains 53,476 observation/field/table rows from 19 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 33 regular files and read 31 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-common-registration-20261006.tar.gz.001.csv](u-common-registration-20261006.tar.gz.001.csv), [u-common-registration-20261006.tar.gz.002.csv](u-common-registration-20261006.tar.gz.002.csv), [u-common-registration-20261006.tar.gz.003.csv](u-common-registration-20261006.tar.gz.003.csv), [u-common-registration-20261006.tar.gz.004.csv](u-common-registration-20261006.tar.gz.004.csv), [u-common-registration-20261006.tar.gz.005.csv](u-common-registration-20261006.tar.gz.005.csv), [u-common-registration-20261006.tar.gz.006.csv](u-common-registration-20261006.tar.gz.006.csv).
