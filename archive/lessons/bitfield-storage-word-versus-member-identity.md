# A bitfield access was labeled with the storage word's first member

An ownership inventory can locate the correct integer storage word while naming the wrong source bitfield. A typed import generated from that label would preserve an address-sized fact but read or update a different Linux field.

## What happened

The October 1 Z integration report in 8e316fd6 states that E2's task bitfield rows called the word `sched_remote_wakeup`, although eventfd source accessed `in_eventfd` at bit offset five of that word. The report also records frame inputs such as `kiocb` and `iov_iter` outside E2's 25 eventfd ownership crossings. It identified these as required typed-import inputs, not completed lowering. The generated eventfd object still stopped in libbpf before verification; no executed wrong-bit import or repaired full provider is asserted. [Whole dated eventfd integration report](https://github.com/eunomia-bpf/ebpfos/blob/8e316fd6/experiments/z-componentizer/README.md), [integration commit](https://github.com/eunomia-bpf/ebpfos/commit/8e316fd6).

## Root cause

The whole report directly distinguishes a storage-word label from the source member. Inference: lowering or grouping an access by the word address alone loses the bit offset and member identity when several fields share storage. This differs from [discarded BTF bit spans](btf-bitfield-spans-versus-storage-width.md), which later caused an aggregate ABI overlap refusal rather than this field-identification defect. [Whole dated eventfd integration report](https://github.com/eunomia-bpf/ebpfos/blob/8e316fd6/experiments/z-componentizer/README.md), [integration commit](https://github.com/eunomia-bpf/ebpfos/commit/8e316fd6).

## Options and trade-offs

Using the first word member is easy but can change eventfd's task-flag behavior and authority. Refusing unresolved bitfields preserves honest coverage at low effort. Recovering the configured source member, bit offset, width and update mask costs compiler/debug analysis and must retain neighboring fields and synchronization. A native task service could hide that analysis but would keep policy outside compiled code, conflicting with today's design. Stock acceptance of a storage-word load would not establish which source field it means. No performance comparison or bitfield execution result was measured here. [Whole dated eventfd integration report](https://github.com/eunomia-bpf/ebpfos/blob/8e316fd6/experiments/z-componentizer/README.md), [integration commit](https://github.com/eunomia-bpf/ebpfos/commit/8e316fd6).

## Decision and rule location

Z retained the discrepancy as an unresolved integration obligation. [Design Types and layouts, Compilation and Verification](../../docs/design.md) requires the actual source field and layout; [source census authority](source-census-authority.md) distinguishes observations from ownership. Correct compiled eventfd bitfield/import closure remains **open**; the old native-service route is retired. [Whole dated eventfd integration report](https://github.com/eunomia-bpf/ebpfos/blob/8e316fd6/experiments/z-componentizer/README.md), [integration commit](https://github.com/eunomia-bpf/ebpfos/commit/8e316fd6).

## Notice it early

Compare each bitfield inventory row with the original configured member and exact bit span. Include two neighboring fields in one word and verify masks and preserved bits, rather than checking only byte offset, storage type or field count. List frame/caller inputs separately so the ownership table is not mistaken for the complete entry ABI. [Whole dated eventfd integration report](https://github.com/eunomia-bpf/ebpfos/blob/8e316fd6/experiments/z-componentizer/README.md), [integration commit](https://github.com/eunomia-bpf/ebpfos/commit/8e316fd6).
