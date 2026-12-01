# The closure count came from a pass that never split the function

A direct-call closure metric must come from the selected split unit. Reading a similarly named field from an inventory pass can report an empty closure even when the actual emitted object includes source callees.

## What happened

On 2026-10-02, 44fcf3b5 changed the whole-kernel driver to read the selected row of the splitter's flushed manifest. __file_ref_put then reported two same-IR definitions instead of zero on the clean pinned 08c459978 image. Its existing BPF and real four-vCPU stock-load outcomes remained pass; published compiled/admitted totals did not use this column. Raw split manifest, object, loader output and coverage: results/m2-closure-metric-20261002/. [Whole streamed closure metric](https://github.com/eunomia-bpf/ebpfos/blob/44fcf3b5/experiments/m2-busybox-set/closure-metric.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/44fcf3b5).

## Root cause

The complete metric report states that the inventory pass did not split functions. Inference: a field name obscured its producer and stage meaning. [Whole streamed closure metric](https://github.com/eunomia-bpf/ebpfos/blob/44fcf3b5/experiments/m2-busybox-set/closure-metric.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/44fcf3b5).

## Options and trade-offs

Reading the actual selected manifest costs small orchestration work and preserves the source-unit count. Counting ELF symbols can answer another question but may include generated helpers or omit source identity. Treating a zero as proof of no dependencies misstates closure. Today's own-body versus closure-complete metrics require real reachable callee bodies; this reporting repair changes no Linux behavior, stock acceptance or runtime performance. [Whole streamed closure metric](https://github.com/eunomia-bpf/ebpfos/blob/44fcf3b5/experiments/m2-busybox-set/closure-metric.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/44fcf3b5).

## Decision and rule location

The driver used the splitter's selected result. [Design Measurement and Compilation](../../docs/design.md) owns complete bodies and stage-specific counts; [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids promoting bounded checks to proof. Complete stock-admitted closure remains **open**. [Whole streamed closure metric](https://github.com/eunomia-bpf/ebpfos/blob/44fcf3b5/experiments/m2-busybox-set/closure-metric.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/44fcf3b5).

## Notice it early

Use a root with a known same-IR direct callee and inspect both its split manifest and object. Document whether a column counts source definitions, emitted functions or admitted roots. [Whole streamed closure metric](https://github.com/eunomia-bpf/ebpfos/blob/44fcf3b5/experiments/m2-busybox-set/closure-metric.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/44fcf3b5).
