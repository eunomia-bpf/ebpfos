# ENUM64 encoding for map_extra failed before verifier admission

A representable BTF value is not necessarily a supported libbpf map-definition encoding. A map-attribute experiment can fail while opening the ELF, before any stock instruction proof runs.

## What happened

The 2026-10-02 arena-kfunc record retains an experiment encoding map_extra as ENUM64 to supply a map base. The guest libbpf rejected that map definition at open, and the experiment was removed. Separately repairing arena kfunc BTF let libbpf resolve both upstream operations and create ebpfos_component_arena for ethtool_aggregate_rmon_stats, but the stock verifier then rejected callx at instruction 86. No admission followed. Raw: results/m2-arena-kfunc-btf-20261002/{control,patched,loader-map-base}/. [Whole arena-kfunc/map-base record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/arena-kfunc-btf.md).

## Root cause

The complete record identifies libbpf rejection of that ENUM64 definition. It does not establish that every ENUM64 map attribute is unsupported in every library; a wider version claim would be inference beyond the record. [Whole arena-kfunc/map-base record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/arena-kfunc-btf.md).

## Options and trade-offs

Using the actual supported map-definition API avoids this observed open failure, with loader/compiler effort. Inventing another BTF spelling without checking the consumer shifts the error and can lose attribute meaning. The arena/native coexistence route is retired today; ordinary compiled state still needs correct libbpf definitions and stock admission. Correcting an ELF-open input neither repairs indirect-call semantics nor proves memory authority or performance. [Whole arena-kfunc/map-base record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/arena-kfunc-btf.md).

## Decision and rule location

The rejected map-base encoding was removed and the downstream callx failure retained. [Design Compilation and Verification](../../docs/design.md) owns ordinary libbpf objects and actual stock checks; [emission versus loader stages](emission-versus-loader-stage-count.md) keeps the failure stages distinct. The historical experiment is retired. [Whole arena-kfunc/map-base record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/arena-kfunc-btf.md).

## Notice it early

Open a minimal object with the exact libbpf build before running a full guest census. Report map-definition/open errors separately from BTF resolution and verifier instruction rejection. [Whole arena-kfunc/map-base record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/arena-kfunc-btf.md).
