# u-provider-lease-20261004.tar.gz

Recorded 2026-10-10 from `results/u-provider-lease-20261004.tar.gz`. Run date 2026-10-04 (name); workstream U; stored allocation 18,026,496 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> U's completed priority-image selection of the pinned 1,031-function per-function cut
> has **872 compiled / 205 stock-verifier diagnostic admissions / 667
> compiled but rejected** in nine matching-image KVM batches. The
> current decision table records every
> rejection, its exact terminal guest or loader message, source path and
> pattern, owner, and typed-entry comparison. First barriers are **(a) 56
> source/BTF type or provenance lost at lowering or diagnostic entry / (b) 32
> source operations the stock verifier cannot prove with full types / (c) 579
> import, ELF, map, compiler-generated arena, or emitted-form barriers**.
> These are first barriers; removing one can expose another. The table is
> reproducible with cut_decision_table.py, U's
> `results/u-provider-lease-20261004/selected-safe/{coverage,bindings}.tsv`,
> the full guest logs in `selected-safe-guest/`, and V's typed trial under
> `results/v-cut-typed-20261004/u-latest/`. The image SHA-256 is
> `c6bd1e7993ab1808310c0ecbf0e6808dc64b66d1489ab461e1a00e4508f39eb8`;
> the frozen static libbpf archive SHA-256 is
> `a4b7a53989d2d236ba5f45fc6f44c77de1ae4f617d320b75712e380b5f37c092`.

Recorded command/input/tool observations:

- `u-provider-lease-20261004/expanded-guest/guest-0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct  4 11:32:09 UTC 2026
- `u-provider-lease-20261004/selected-guest/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct  4 11:32:09 UTC 2026
- `u-provider-lease-20261004/selected-guest/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct  4 11:32:09 UTC 2026

Observed results (source statements, including failed attempts):

- `u-provider-lease-20261004/selected/coverage.tsv`: counts.first_failure.unresolved_external_btf=109
- `u-provider-lease-20261004/selected/coverage.tsv`: counts.first_failure.unmapped_x86_operation=93
- `u-provider-lease-20261004/selected/coverage.tsv`: rows=1031
- `u-provider-lease-20261004/base/coverage.tsv`: numeric.indirect_calls.count=1031
- `u-provider-lease-20261004/base/coverage.tsv`: numeric.native_calls.count=1031
- `u-provider-lease-20261004/base/bindings.tsv`: rows=1031

The extract contains 81,278 observation/field/table rows from 75 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,117 regular files and read 975 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [u-provider-lease-20261004.tar.gz.001.csv](u-provider-lease-20261004.tar.gz.001.csv), [u-provider-lease-20261004.tar.gz.002.csv](u-provider-lease-20261004.tar.gz.002.csv), [u-provider-lease-20261004.tar.gz.003.csv](u-provider-lease-20261004.tar.gz.003.csv), [u-provider-lease-20261004.tar.gz.004.csv](u-provider-lease-20261004.tar.gz.004.csv), [u-provider-lease-20261004.tar.gz.005.csv](u-provider-lease-20261004.tar.gz.005.csv), [u-provider-lease-20261004.tar.gz.006.csv](u-provider-lease-20261004.tar.gz.006.csv), [u-provider-lease-20261004.tar.gz.007.csv](u-provider-lease-20261004.tar.gz.007.csv), [u-provider-lease-20261004.tar.gz.008.csv](u-provider-lease-20261004.tar.gz.008.csv), [u-provider-lease-20261004.tar.gz.009.csv](u-provider-lease-20261004.tar.gz.009.csv), [u-provider-lease-20261004.tar.gz.010.csv](u-provider-lease-20261004.tar.gz.010.csv).
