# r-unified-c850-reuse-20261006.tar.gz

Recorded 2026-10-10 from `results/r-unified-c850-reuse-20261006.tar.gz`. Run date 2026-10-06 (name); workstream R; stored allocation 1,179,648 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/NATIVE-COHORT.md](../../../docs/history/runtime-before-end-state/NATIVE-COHORT.md):

> Raw `results/r-unified-c850-reuse-20261006.tar.gz`; full verdicts,entry reports,
> paired comparison,commands and both guest consoles. Source comparison tables
> were recovered as data only from `results/m2-unified-c850-20261006.tar.gz`.
> No removed generator was extracted or called. Source native/IR/object archives
> stay outside R results; the source variant's completed scratch was retired by M2.
> Next integrate generic compiler landings on this matching992 baseline and
> freshly load all final forms, then compose all admissions together again.

Recorded command/input/tool observations:

- `r-unified-c850-reuse-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Tue Oct  6 09:59:31 UTC 2026
- `r-unified-c850-reuse-20261006/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Tue Oct  6 09:59:31 UTC 2026
- `r-unified-c850-reuse-20261006/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Tue Oct  6 09:59:31 UTC 2026

Observed results (source statements, including failed attempts):

- `r-unified-c850-reuse-20261006/baseline/build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `r-unified-c850-reuse-20261006/baseline/build.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=39
- `r-unified-c850-reuse-20261006/12110-program-entry.json`: vm_stat_account.argument_words=3
- `r-unified-c850-reuse-20261006/12110-program-entry.json`: vm_stat_account.attach_btf_id=58368
- `r-unified-c850-reuse-20261006/12110-program-entry.json`: vm_stat_account.entry=ebpfos_program
- `r-unified-c850-reuse-20261006/stock-loads.tsv`: outcomes[765].failure=native_kfunc_permission
- `r-unified-c850-reuse-20261006/stock-loads.tsv`: outcomes[766].failure=other_verifier_or_interleaved
- `r-unified-c850-reuse-20261006/stock-loads.tsv`: outcomes[767].failure=other_verifier_or_interleaved

The extract contains 79,559 observation/field/table rows from 794 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 813 regular files and read 810 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-unified-c850-reuse-20261006.tar.gz.001.csv](r-unified-c850-reuse-20261006.tar.gz.001.csv), [r-unified-c850-reuse-20261006.tar.gz.002.csv](r-unified-c850-reuse-20261006.tar.gz.002.csv), [r-unified-c850-reuse-20261006.tar.gz.003.csv](r-unified-c850-reuse-20261006.tar.gz.003.csv), [r-unified-c850-reuse-20261006.tar.gz.004.csv](r-unified-c850-reuse-20261006.tar.gz.004.csv), [r-unified-c850-reuse-20261006.tar.gz.005.csv](r-unified-c850-reuse-20261006.tar.gz.005.csv), [r-unified-c850-reuse-20261006.tar.gz.006.csv](r-unified-c850-reuse-20261006.tar.gz.006.csv), [r-unified-c850-reuse-20261006.tar.gz.007.csv](r-unified-c850-reuse-20261006.tar.gz.007.csv), [r-unified-c850-reuse-20261006.tar.gz.008.csv](r-unified-c850-reuse-20261006.tar.gz.008.csv), [r-unified-c850-reuse-20261006.tar.gz.009.csv](r-unified-c850-reuse-20261006.tar.gz.009.csv).
