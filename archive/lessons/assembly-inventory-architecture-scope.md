# Path filtering counted foreign architecture and GPU assembly as x86

A textual whole-tree assembly inventory needs an explicit architecture scope. Directory-name heuristics can miss direct files, use mismatching path prefixes, or classify generic-path foreign code as x86.

## What happened

The 2026-10-03 assembly status and 54d5b535 identify parts[:-1] skipping a foreign directory's own files, inflating inline x86 sites by about 940. Unprefixed NON_X86_DIRS also failed to match repository-relative paths, counting twenty GPU sites as x86. e41ca35d and cb45fc3b tagged whole-file foreign sources under generic paths using actual configuration dependencies. Totals retained foreign/GPU observations separately from the x86 subtotal. Generic shared files with other-ISA ifdefs remained textual observations, not preprocessed configured code. Evidence is the committed inventories and corrections; no KVM admission was measured. [Whole assembly status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/a-asm/STATUS.md), [component filter fix](https://github.com/eunomia-bpf/ebpfos/commit/54d5b535), [generic-path correction](https://github.com/eunomia-bpf/ebpfos/commit/cb45fc3b).

## Root cause

The full status identifies path-component loss, inconsistent prefixes and incomplete per-file architecture classification. Inference: one directory convention was treated as the configured build boundary. [Whole assembly status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/a-asm/STATUS.md), [component filter fix](https://github.com/eunomia-bpf/ebpfos/commit/54d5b535), [generic-path correction](https://github.com/eunomia-bpf/ebpfos/commit/cb45fc3b).

## Options and trade-offs

Consistent full-path filtering repairs the observed scanner bugs cheaply but cannot evaluate preprocessing. Following configured compiler inputs and decoded instructions takes more compiler work and gives the actual emitted surface. Keeping foreign/GPU rows is useful for scanner comparison when explicitly separated. These reporting choices change no Linux semantics, stock acceptance or performance; today's configured native input and whole-image compilation avoid treating a source census as authority. [Whole assembly status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/a-asm/STATUS.md), [component filter fix](https://github.com/eunomia-bpf/ebpfos/commit/54d5b535), [generic-path correction](https://github.com/eunomia-bpf/ebpfos/commit/cb45fc3b).

## Decision and rule location

Historical reports used the x86 subtotal and retained scope limits. [Design Compilation and Measurement](../../docs/design.md) owns configured input and actual failures; [source census authority](source-census-authority.md) keeps inventory separate from proof. The named filters were fixed; general configured assembly lifting remains **open**. [Whole assembly status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/a-asm/STATUS.md), [component filter fix](https://github.com/eunomia-bpf/ebpfos/commit/54d5b535), [generic-path correction](https://github.com/eunomia-bpf/ebpfos/commit/cb45fc3b).

## Notice it early

Test a direct file and nested file in the same foreign directory, repository-relative prefixes, GPU paths and generic-path foreign files. Compare configured Makefile/Kconfig selection with textual totals. [Whole assembly status](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/a-asm/STATUS.md), [component filter fix](https://github.com/eunomia-bpf/ebpfos/commit/54d5b535), [generic-path correction](https://github.com/eunomia-bpf/ebpfos/commit/cb45fc3b).
