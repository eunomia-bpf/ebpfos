# contributor-net-difftest-20261002T013257Z.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/omp-net-difftest-20261002T013257Z.tar.gz`. Run date 2026-10-02T01:32:57Z (name); lane contributor; stored allocation 9,621,504 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/difftest/STATUS.md](../../../docs/history/toolchain-before-end-state/difftest/STATUS.md):

> Net differential (real KVM, lane M3 generated dummy provider vs native
> `dummy0`): the `net` kind drives a live netdev through the netdev route
> (`/dev/ebpfos-netdev-route`) using the shared engine in `net_adapter.h`
> (`dt_net_*`), so linux/buggy/component adapters differ only in the operation
> shim. Determinism: `dt_net_tx`/`dt_net_get_stats` use engine-owned counters
> rather than `/proc/net/dev`, which races asynchronous background frames (ARP,
> IPv6 DAD/NS); a device-counter delta was observed off by +2 pkts/+1024 B plus
> a 28 B IPv6 NS. The generated `dummy` package (`net_device_ops`, mask `0x7e`)
> was driven kind by kind: seeds 7/300, 99/500 and 1234/800 all pass with 0
> divergences (`DIFTTEST_KVM_PASS`, `GUEST_LINUX_RC=0`) at
> `results/omp-net-difftest-20261002T013257Z/difftest/console.log` (stats probe
> below) and `...013411Z`/`...013420Z`, and again after the adapter was made
> package-generic at `...T022311Z`. `component=405 linux=0 faults=0 mask=0xfe`
> (the pre-generic default) and later `component=400 linux=0 faults=0 mask=0x7e`
> (the package's own signature) printed by the adapter's close path prove the
> route dispatched every operation to the component, so the 0 divergences are
> not a native fallback.

From [docs/lessons/guest-setup-heredoc.md](../../../docs/lessons/guest-setup-heredoc.md):

> On 2026-10-02 46a7ca89 found that the quoted `/init` here-document retained `${DIFTTEST_INIT_PRE:-}` rather than expanding the host-provided commands. The correction wrote the supplied text to `/bin/init-pre` and sourced it in the guest before replay. The complete runner at that commit shows both expansion stages. The full differential status records three real KVM dummy-device comparisons at seeds 7/300, 99/500 and 1234/800 with zero divergences. Raw: `results/omp-net-difftest-20261002T013257Z.tar.gz`, `results/omp-net-difftest-20261002T013411Z.tar.gz`, and `results/omp-net-difftest-20261002T013420Z.tar.gz`. The early adapter printed `component=405 linux=0 faults=0 mask=0xfe`; the report distinguishes that adapter mask from the generated package's `0x7e`. These are historical bounded native-route comparisons, not an eBPF kernel boot.

Recorded command/input/tool observations:

- `omp-net-difftest-20261002T013257Z/difftest/console.log`: [    0.000000] Linux version 7.1.8-00207-g08c45997813a-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #67 SMP PREEMPT_DYNAMIC Fri Oct  2 01:29:45 UTC 2026

Observed results (source statements, including failed attempts):

- `omp-net-difftest-20261002T013257Z/difftest/console.log`: [    0.000000] Command line: console=ttyS0 panic=-1
- `omp-net-difftest-20261002T013257Z/difftest/console.log`: [    0.042388] Kernel command line: console=ttyS0 panic=-1

The extract contains 1 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,070 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [contributor-net-difftest-20261002T013257Z.tar.gz.key-001.csv](omp-net-difftest-20261002T013257Z.tar.gz.key-001.csv).
