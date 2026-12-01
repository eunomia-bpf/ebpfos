# m3-vnet-rx-provider-load-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-vnet-rx-provider-load-20261001.tar.gz`. Run date 2026-10-01 (name); workstream M3; stored allocation 8,843,264 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-rx-live-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-rx-live-summary.md):

> The earlier virtio-net config IRQ takeover also passed all four phases in
> this kernel build, confirming both generated routes coexist. Raw provider
> and route IR: `results/m3-vnet-rx-provider-20261001/`; stock-verifier load:
> `results/m3-vnet-rx-provider-load-20261001/guest.log`; live kernel build
> and guest: `results/m3-vnet-rx-live-20261001/`; config regression:
> `results/m3-vnet-config-regress-20261001/guest.log`.

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-rx-provider-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-rx-provider-summary.md):

> The non-sleepable IRQ import filter found **zero imports and zero rejections**.
> The 29-instruction program loaded on the stock verifier in a real KVM guest
> (Linux `7.1.8-00195-g2b1a4f66ec4a`, Clang/LLD 18.1.3). `BPF_PROG_TEST_RUN`
> returned effect intent 1 for both already-scheduled and eligible private
> images; the image checks that the call count increments once and callback
> suppression follows eligibility. Raw build:
> `results/m3-vnet-rx-provider-20261001/`; raw KVM output:
> `results/m3-vnet-rx-provider-load-20261001/guest.log`.

Recorded command/input/tool observations:

- `m3-vnet-rx-provider-load-20261001/guest.log`: [    0.000000] Linux version 7.1.8-00195-g2b1a4f66ec4a (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT_DYNAMIC Thu Oct  1 23:18:10 UTC 2026

Observed results (source statements, including failed attempts):

- `m3-vnet-rx-provider-load-20261001/guest.log`: libbpf: BTF loading error: -EINVAL
- `m3-vnet-rx-provider-load-20261001/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-vnet-rx-provider-load-20261001/guest.log`: libbpf: Error loading ELF section .BTF.ext: -EINVAL. Ignored and continue.
- `m3-vnet-rx-provider-load-20261001/guest.log`: libbpf: Error loading .BTF into kernel: -EINVAL. BTF is optional, ignoring.
- `m3-vnet-rx-provider-load-20261001/guest.log`: M3_RX_CASE eligible=0 error=0 intent=1
- `m3-vnet-rx-provider-load-20261001/guest.log`: M3_RX_CASE eligible=1 error=0 intent=1
- `m3-vnet-rx-provider-load-20261001/guest.log`: M3_RX_PROVIDER_PASS

The extract contains 13 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 10 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m3-vnet-rx-provider-load-20261001.tar.gz.key-001.csv](m3-vnet-rx-provider-load-20261001.tar.gz.key-001.csv).
