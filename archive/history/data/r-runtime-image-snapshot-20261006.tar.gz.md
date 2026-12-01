# r-runtime-image-snapshot-20261006.tar.gz

Recorded 2026-10-10 from `results/r-runtime-image-snapshot-20261006.tar.gz`. Run date 2026-10-06 (name); workstream R; stored allocation 1,150,976 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/NATIVE-COHORT.md](../../../docs/history/runtime-before-end-state/NATIVE-COHORT.md):

> Raw `results/r-runtime-image-snapshot-20261006.tar.gz`:810 payloads verified,
> 1150592 bytes, SHA256 `a7ac311db066cb718abec5537706d25d3e82ae2239d9d4b1fb05e238a1c83a14`. Expanded results,
> owned guest scratch and image copies retired afterward. The old R260 build
> and R9ac extracted-IR archive were also retired; shared SDK/native inputs
> and the M2 final-object archive remain.

Recorded command/input/tool observations:

- `r-runtime-image-snapshot-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Tue Oct  6 09:59:31 UTC 2026
- `r-runtime-image-snapshot-20261006/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Tue Oct  6 09:59:31 UTC 2026
- `r-runtime-image-snapshot-20261006/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Tue Oct  6 09:59:31 UTC 2026

Observed results (source statements, including failed attempts):

- `r-runtime-image-snapshot-20261006/build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `r-runtime-image-snapshot-20261006/build.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=39
- `r-runtime-image-snapshot-20261006/12110-program-entry.json`: vm_stat_account.argument_words=3
- `r-runtime-image-snapshot-20261006/12110-program-entry.json`: vm_stat_account.attach_btf_id=58368
- `r-runtime-image-snapshot-20261006/12110-program-entry.json`: vm_stat_account.entry=ebpfos_program
- `r-runtime-image-snapshot-20261006/stock-loads.tsv`: outcomes[765].failure=native_kfunc_permission
- `r-runtime-image-snapshot-20261006/stock-loads.tsv`: outcomes[766].failure=other_verifier_or_interleaved
- `r-runtime-image-snapshot-20261006/stock-loads.tsv`: outcomes[767].failure=other_verifier_or_interleaved

The extract contains 61,155 observation/field/table rows from 790 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 810 regular files and read 807 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-runtime-image-snapshot-20261006.tar.gz.001.csv](r-runtime-image-snapshot-20261006.tar.gz.001.csv), [r-runtime-image-snapshot-20261006.tar.gz.002.csv](r-runtime-image-snapshot-20261006.tar.gz.002.csv), [r-runtime-image-snapshot-20261006.tar.gz.003.csv](r-runtime-image-snapshot-20261006.tar.gz.003.csv), [r-runtime-image-snapshot-20261006.tar.gz.004.csv](r-runtime-image-snapshot-20261006.tar.gz.004.csv), [r-runtime-image-snapshot-20261006.tar.gz.005.csv](r-runtime-image-snapshot-20261006.tar.gz.005.csv), [r-runtime-image-snapshot-20261006.tar.gz.006.csv](r-runtime-image-snapshot-20261006.tar.gz.006.csv), [r-runtime-image-snapshot-20261006.tar.gz.007.csv](r-runtime-image-snapshot-20261006.tar.gz.007.csv).
