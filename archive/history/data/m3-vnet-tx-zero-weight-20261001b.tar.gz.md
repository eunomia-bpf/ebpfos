# m3-vnet-tx-zero-weight-20261001b.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-vnet-tx-zero-weight-20261001b.tar.gz`. Run date 2026-10-01 (name); workstream M3; stored allocation 8,871,936 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-tx-live-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-tx-live-summary.md):

> In a separate KVM boot with `virtio_net.napi_tx=0`, the route was attached
> before the first TX completion. That completion ran natively with the route
> still active: native 1, component 0, faults 0. An initial zero-weight test
> sent traffic before attachment and consumed the only observed completion;
> its failed raw run remains at `results/m3-vnet-tx-zero-weight-20261001/`.
> The corrected run is `results/m3-vnet-tx-zero-weight-20261001b/`.

Recorded command/input/tool observations:

- `m3-vnet-tx-zero-weight-20261001b/guest.log`: [    0.000000] Linux version 7.1.8-00197-g860ca4a0b403 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #8 SMP PREEMPT_DYNAMIC Thu Oct  1 23:52:29 UTC 2026

Observed results (source statements, including failed attempts):

- `m3-vnet-tx-zero-weight-20261001b/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1 virtio_net.napi_tx=0
- `m3-vnet-tx-zero-weight-20261001b/guest.log`: M3_TX_ZERO_WEIGHT_LIVE_PASS

The extract contains 2 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 12 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m3-vnet-tx-zero-weight-20261001b.tar.gz.key-001.csv](m3-vnet-tx-zero-weight-20261001b.tar.gz.key-001.csv).
