# p-loop-large-20261005.tar.gz

Recorded 2026-10-10 from `results/p-loop-large-20261005.tar.gz`. Run date 2026-10-05 (name); lane P; stored allocation 7,278,592 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/p-loop-native-entries/COPY-LOOPS.md](../../../docs/history/toolchain-before-end-state/p-loop-native-entries/COPY-LOOPS.md):

> The matching native image SHA-256 is
> `9a64073c50455026d8368705c0f8bd7652c2c3b62d93c3ca803075d427bcd876`;
> source **5ed9fab6c**, LLVM **18.1.3**. No kernel change is needed.
> Raw `results/p-x86-next-20261005.tar.gz` holds the compiler recipe, native
> tests, initial failed/incomplete diagnostics, full cohort build, stock and
> composed guests, reporter output and `comparison.json`. The initial prefix
> and targeted fixpoint failures are diagnostics, not cohort measurements.
> Previous evidence is `results/p-loop-large-20261005.tar.gz`. Completed own
> outputs were removed; one kernel build is retained, with images/IR outside
> results. No deleted Python generator is restored or called.

Recorded command/input/tool observations:

- `p-loop-large-20261005/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 11:05:28 UTC 2026
- `p-loop-large-20261005/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 11:05:28 UTC 2026
- `p-loop-large-20261005/kvm-final/console.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #16 SMP PREEMPT Mon Oct  5 13:27:59 UTC 2026

Observed results (source statements, including failed attempts):

- `p-loop-large-20261005/selected/outcomes.tsv`: counts.first_failure_stage.=1
- `p-loop-large-20261005/selected/outcomes.tsv`: counts.first_failure.=1
- `p-loop-large-20261005/selected/koperation-data/opcode-manifest.tsv`: rows=21
- `p-loop-large-20261005/selected/koperation-data/intrinsic-opcodes.tsv`: rows=4659
- `p-loop-large-20261005/selected/koperation-data/intrinsic-opcodes.tsv`: counts.mc_opcode.MOV64rr=4659
- `p-loop-large-20261005/stock-selected/build.tsv`: counts.stage.built=1
- `p-loop-large-20261005/stock-selected/build.tsv`: counts.reason.=1
- `p-loop-large-20261005/stock-selected/build.tsv`: outcomes[0].reason=

The extract contains 141,578 observation/field/table rows from 1862 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 32,426 regular files and read 17,151 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- p-loop-large-20261005/selected/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-loop-large-20261005/selected/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-loop-large-20261005/cohort/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-loop-large-20261005/cohort/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-loop-large-20261005/5ed-cohort/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-loop-large-20261005/5ed-cohort/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-loop-large-20261005.tar.gz.001.csv](p-loop-large-20261005.tar.gz.001.csv), [p-loop-large-20261005.tar.gz.002.csv](p-loop-large-20261005.tar.gz.002.csv), [p-loop-large-20261005.tar.gz.003.csv](p-loop-large-20261005.tar.gz.003.csv), [p-loop-large-20261005.tar.gz.004.csv](p-loop-large-20261005.tar.gz.004.csv), [p-loop-large-20261005.tar.gz.005.csv](p-loop-large-20261005.tar.gz.005.csv), [p-loop-large-20261005.tar.gz.006.csv](p-loop-large-20261005.tar.gz.006.csv), [p-loop-large-20261005.tar.gz.007.csv](p-loop-large-20261005.tar.gz.007.csv), [p-loop-large-20261005.tar.gz.008.csv](p-loop-large-20261005.tar.gz.008.csv), [p-loop-large-20261005.tar.gz.009.csv](p-loop-large-20261005.tar.gz.009.csv), [p-loop-large-20261005.tar.gz.010.csv](p-loop-large-20261005.tar.gz.010.csv), [p-loop-large-20261005.tar.gz.011.csv](p-loop-large-20261005.tar.gz.011.csv), [p-loop-large-20261005.tar.gz.012.csv](p-loop-large-20261005.tar.gz.012.csv), [p-loop-large-20261005.tar.gz.013.csv](p-loop-large-20261005.tar.gz.013.csv), [p-loop-large-20261005.tar.gz.014.csv](p-loop-large-20261005.tar.gz.014.csv), [p-loop-large-20261005.tar.gz.015.csv](p-loop-large-20261005.tar.gz.015.csv).
