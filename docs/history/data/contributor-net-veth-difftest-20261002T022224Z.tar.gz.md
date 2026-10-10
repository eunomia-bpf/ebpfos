# contributor-net-veth-difftest-20261002T022224Z.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/omp-net-veth-difftest-20261002T022224Z.tar.gz`. Run date 2026-10-02T02:22:24Z (name); lane contributor; stored allocation 9,662,464 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/difftest/STATUS.md](../../../docs/history/toolchain-before-end-state/difftest/STATUS.md):

> Generated-package veth differential (real KVM, lane M3 generated veth
> provider vs native `ve0`): the `veth` trace opens a private `ve0`/`ve1` pair
> in the throwaway namespace (rtnetlink `RTM_NEWLINK`/`VETH_INFO_PEER`), leaves
> the peer down and address-free so received frames do not loop back, and
> exercises the three methods the veth package dispatches: `ndo_start_xmit`
> (bit 1), `ndo_set_mac_address` (bit 4) and `ndo_get_iflink` (bit 7, mask
> `0x92`). `ip link set ve0 carrier` is skipped (veth rejects `IFLA_CARRIER`
> with `EOPNOTSUPP`; carrier follows the peer). The generated `veth` package
> passes seeds 7/300, 99/500 and 1234/800 with 0 divergences
> (`DIFTTEST_KVM_PASS`, `GUEST_LINUX_RC=0`) at
> `results/omp-net-veth-difftest-20261002T022224Z/difftest/console.log` and
> `...022333Z`/`...022346Z`. `M3_NET_STATS linux=0 component=190 faults=0
> mask=0x92` (resp. 345) printed by the adapter's close path proves the route
> dispatched every operation to the component, so the 0 divergences are not a
> native fallback.

From [docs/lessons/network-background-counters.md](../../../docs/lessons/network-background-counters.md):

> On 2026-10-02 78f18d0b introduced deterministic dummy-device traces. The differential record reports extra device-counter observations of two packets/1,024 bytes and a 28-byte IPv6 neighbor-solicitation frame from asynchronous ARP and IPv6 setup. The test engine then counted frames it explicitly submitted. Veth controls kept the peer down/address-free, and skipped unsupported IFLA_CARRIER requests rather than inventing success. Three seeded KVM runs compared full streams and retained component/native/fault counts. Raw: `results/omp-net-difftest-20261002T013257Z/`, `results/omp-net-veth-difftest-20261002T022224Z/` and sibling runs listed in the source. These validate the stated trace subset, not all driver statistics.

Recorded command/input/tool observations:

- `omp-net-veth-difftest-20261002T022224Z/difftest/console.log`: [    0.000000] Linux version 7.1.8-00207-g08c45997813a-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #67 SMP PREEMPT_DYNAMIC Fri Oct  2 01:29:45 UTC 2026

Observed results (source statements, including failed attempts):

- `omp-net-veth-difftest-20261002T022224Z/difftest/console.log`: [    0.000000] Command line: console=ttyS0 panic=-1
- `omp-net-veth-difftest-20261002T022224Z/difftest/console.log`: [    0.020399] Kernel command line: console=ttyS0 panic=-1

The extract contains 1 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,070 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [contributor-net-veth-difftest-20261002T022224Z.tar.gz.key-001.csv](omp-net-veth-difftest-20261002T022224Z.tar.gz.key-001.csv).
