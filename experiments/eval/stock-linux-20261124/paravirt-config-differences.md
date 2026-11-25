# Stock, Native and AOT configuration differences for RQ6

Question (coordinator 2026-11-25 00:30, item22/26): record the exact
stock-versus-Native/AOT configuration differences for paravirtual KVM guest
support, the timer tick, preemption and the neighbouring performance options,
so the quiet stock/Native/AOT triples can be read with those differences in
view.

This is a host-side configuration record. No setting changed, nothing was
rebuilt, and no guest ran for it.

## Inputs

- `stock.config` — the `.config` member of the official Ubuntu mainline
  v7.1.8 headers package recorded in `config.json`, i.e. the same build as the
  `stock.vmlinuz` that boots in the stock arms.
- Native/AOT: the kernel config the realtime runner actually records and boots.
  The boot-only runs of job1604/1605 write it into their `configuration.json`
  as `requested_kernel_config`; it is byte-identical in content to
  `inputs/kernel.config` (732 `CONFIG_` records, `CONFIG_HZ=1000`).

One caveat is recorded rather than hidden: the staged tree also contains
`inputs/native-sequence-control/kernel.config`, which differs from
`inputs/kernel.config` in 11 records, among them `HZ=250` and
`HIGH_RES_TIMERS` off. It is a sequence-control preparation, not the config
the realtime runner invoked, and the figures here are from the config the run
recorded.

`extract-ikconfig` cannot confirm the config from the images: it returns
`Cannot find kernel config` for `native.bzImage`, `aot.bzImage` and
`stock.vmlinuz` alike, so no image is claimed to embed its config. The
comparison is between the recorded config texts, which is exactly what the
runner and the archive deliver.

## Method

`paravirt-config-differences.csv` lists 44 options in six groups with both
recorded values. `absent` means the option has no record in that config, and
is never converted to `n`. Where Native has no record because of a Kconfig
gate, the row says so and the gate was read in the frozen source:
`menuconfig HYPERVISOR_GUEST` is at `arch/x86/Kconfig:796`, `if
HYPERVISOR_GUEST` at 806, and `PARAVIRT`, `PARAVIRT_XXL`,
`PARAVIRT_SPINLOCKS`, `KVM_GUEST`, `PARAVIRT_TIME_ACCOUNTING` and
`PARAVIRT_CLOCK` are all declared inside that block through its `endif` at
933. `KVM_GUEST_MEMFD` and `KVM_ASYNC_PF` are gated by `KVM_GUEST` in
`virt/kvm/Kconfig`.

Of the 44 options, 18 are identical and 26 differ.

## Result

| Option | Native/AOT | Ubuntu stock |
|---|---|---|
| `CONFIG_HZ` | 1000 | 1000 |
| `CONFIG_HZ_PERIODIC` | y | n |
| `CONFIG_NO_HZ_FULL` | n | y |
| `CONFIG_PREEMPT_DYNAMIC` | n | y |
| `CONFIG_PREEMPT_LAZY` | y | y |
| `CONFIG_HYPERVISOR_GUEST` | n | y |
| `CONFIG_PARAVIRT` | absent (gate off) | y |
| `CONFIG_PARAVIRT_SPINLOCKS` | absent (gate off) | y |
| `CONFIG_PARAVIRT_CLOCK` | absent (gate off) | y |
| `CONFIG_KVM_GUEST` | absent (gate off) | y |
| `CONFIG_NR_CPUS` | 8 | 8192 |
| `CONFIG_SCHED_MC` / `CONFIG_SCHED_CORE` | n / n | y / y |
| `CONFIG_CPU_MITIGATIONS` | n | y |
| `CONFIG_RANDOMIZE_BASE` | absent | y |
| `CONFIG_TRANSPARENT_HUGEPAGE` | n | y |
| `CONFIG_VIRTIO_PCI` | y | y |
| `CONFIG_VIRTIO_BALLOON` / `CONFIG_VIRTIO_MMIO` | n / n | y / y |
| `CONFIG_OVERLAY_FS` | y | m |

The load-bearing difference for a KVM guest is the hypervisor block. Native
and AOT set `HYPERVISOR_GUEST=n`, so the whole paravirtual family is compiled
out: no pv clock, no `pvqspinlock`, no steal-time accounting, no `KVM_GUEST`
CPUID setup. Both keep `HZ=1000`; they differ from stock in the tick mode
(`HZ_PERIODIC=y` versus `NO_HZ_FULL=y`) and in `PREEMPT_DYNAMIC`.

## Limits

- This is a configuration record. It is not a performance measurement and it
  attributes no ratio to any single option: stock arms also ran on a
  differently configured host (`case5-verified-view/gvisor-vm-20261124`
  records 69--80% steal in its stock windows on an oversubscribed host), and
  the quiet triples are what such attribution needs.
- One asymmetry is a direct consequence of the table and should be read with
  it: Native reports zero steal time because `PARAVIRT_TIME_ACCOUNTING` is
  gated off by `HYPERVISOR_GUEST=n`, not because no vCPU time was stolen. A
  steal figure is therefore comparable only between guests with the same
  hypervisor block.
- `absent` rows are absence of a record, not a value. Six of them have a
  Kconfig explanation; the rest are simply unrecorded by the Native config.
- No image is claimed to carry an extractable config, because none does.