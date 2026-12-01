# u-provider-propagation-20261004.tar.gz

Recorded 2026-10-10 from `results/u-provider-propagation-20261004.tar.gz`. Run date 2026-10-04 (name); workstream U; stored allocation 9,801,728 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/PROVIDER-PROPAGATION.md](../../archive/experiments/u-imports/PROVIDER-PROPAGATION.md):

> Raw compiler and guest evidence: `results/u-provider-propagation-20261004/`
> (`affected4`, `affected4-guest`, `round2`, `round2-guest`,
> `selected-round1`, `selected-round1-guest`). Comparison baseline:
> `results/u-abi-fallback-20261004/provider-selected-f696-load/coverage.tsv`.
> The four-vCPU guest used the pinned `f696333e3` source/config variant with the
> generated 18-entry kfunc set; image SHA-256
> `290bfa776d8feb92106ecd7426152d8d6f0d9b8bd373e8afb63cc213b984bab6`.

Recorded command/input/tool observations:

- `u-provider-propagation-20261004/selected-round1-guest/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 08:52:07 UTC 2026
- `u-provider-propagation-20261004/selected-round1-guest/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 08:52:07 UTC 2026
- `u-provider-propagation-20261004/selected-round1-guest/guest-3/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 08:52:07 UTC 2026

Observed results (source statements, including failed attempts):

- `u-provider-propagation-20261004/round2/coverage.tsv`: counts.first_failure.=1
- `u-provider-propagation-20261004/round2/native-btf-functions.txt`: __bpf_trace_bpf_xdp_link_attach_failed
- `u-provider-propagation-20261004/round2/inventory/functions.tsv`: rows=20895
- `u-provider-propagation-20261004/round2/inventory/functions.tsv`: numeric.internal_calls.count=20895
- `u-provider-propagation-20261004/round2/inventory/functions.tsv`: numeric.donor_calls.count=20895
- `u-provider-propagation-20261004/selected-round1/coverage.tsv`: numeric.indirect_calls.count=1031
- `u-provider-propagation-20261004/selected-round1/coverage.tsv`: numeric.native_calls.count=1031
- `u-provider-propagation-20261004/selected-round1/bindings.tsv`: rows=868

The extract contains 45,936 observation/field/table rows from 32 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 217 regular files and read 138 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [u-provider-propagation-20261004.tar.gz.001.csv](u-provider-propagation-20261004.tar.gz.001.csv), [u-provider-propagation-20261004.tar.gz.002.csv](u-provider-propagation-20261004.tar.gz.002.csv), [u-provider-propagation-20261004.tar.gz.003.csv](u-provider-propagation-20261004.tar.gz.003.csv), [u-provider-propagation-20261004.tar.gz.004.csv](u-provider-propagation-20261004.tar.gz.004.csv), [u-provider-propagation-20261004.tar.gz.005.csv](u-provider-propagation-20261004.tar.gz.005.csv), [u-provider-propagation-20261004.tar.gz.006.csv](u-provider-propagation-20261004.tar.gz.006.csv).
