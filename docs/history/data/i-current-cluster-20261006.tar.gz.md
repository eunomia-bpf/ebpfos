# i-current-cluster-20261006.tar.gz

Recorded 2026-10-10 from `results/i-current-cluster-20261006.tar.gz`. Run date 2026-10-06 (name); lane I; stored allocation 4,612,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> Raw original failure rows, all current verdicts and joined transitions,
> full build/report/configuration, all 768 input hashes, exact 22 admitted
> objects/entry reports, native authority/address/candidate records and both
> guest consoles are archived in
> `results/i-current-cluster-20261006.tar.gz` (**78 hash-verified files /
> 4,609,929 compressed bytes**). No extra build or guest duplicates M2's
> completed full round. Product-path Python/regex added or restored: **zero**.

Recorded command/input/tool observations:

- `i-current-cluster-20261006/round/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Tue Oct  6 09:59:31 UTC 2026
- `i-current-cluster-20261006/round/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Tue Oct  6 09:59:31 UTC 2026
- `i-current-cluster-20261006/round/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Tue Oct  6 09:59:31 UTC 2026

Observed results (source statements, including failed attempts):

- `i-current-cluster-20261006/cohort.tsv`: counts.first_failure.=992
- `i-current-cluster-20261006/cohort.tsv`: outcomes[0].first_failure=
- `i-current-cluster-20261006/cohort.tsv`: rows=992
- `i-current-cluster-20261006/round/whole-0.log`: indirect_candidates	tty_ldisc_failto	2934	2	struct.tty_ldisc_ops:2
- `i-current-cluster-20261006/round/whole-0.log`: indirect_candidates	input_pass_values	3613	74	type
- `i-current-cluster-20261006/round/whole-0.log`: indirect_candidates	input_pass_values	3614	74	type

The extract contains 57,998 observation/field/table rows from 46 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 79 regular files and read 55 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- i-current-cluster-20261006/object-sha256.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [i-current-cluster-20261006.tar.gz.001.csv](i-current-cluster-20261006.tar.gz.001.csv), [i-current-cluster-20261006.tar.gz.002.csv](i-current-cluster-20261006.tar.gz.002.csv), [i-current-cluster-20261006.tar.gz.003.csv](i-current-cluster-20261006.tar.gz.003.csv), [i-current-cluster-20261006.tar.gz.004.csv](i-current-cluster-20261006.tar.gz.004.csv), [i-current-cluster-20261006.tar.gz.005.csv](i-current-cluster-20261006.tar.gz.005.csv), [i-current-cluster-20261006.tar.gz.006.csv](i-current-cluster-20261006.tar.gz.006.csv).
