# Missing inline sites were mistaken for multi-instruction-only forms

A mnemonic present in a lowering table but absent from an inline source inventory does not thereby occur inside a multi-instruction form. Set membership and the reason for missing source coverage are separate observations.

## What happened

On 2026-10-03, b8c6a696 corrected form-coverage.py and its STATUS explanation: eight table mnemonics with no inline site had been described as multi-instruction-only, although every one led a table row. Two, btsq and ud2, occurred in assembly files; six, btq, btrq, stac, xaddl, xaddq and xchgq, occurred on neither source surface. The repair separated those cases and retained host report controls. It ran no new KVM admission or source execution; the inventory was not a compiler acceptance measurement. [Correction and commit body](https://github.com/eunomia-bpf/ebpfos/commit/b8c6a696), [whole retained form report](../history/retired-archive/history/retired-experiments/a-asm/SUMMARY-form-coverage.md).

## Root cause

Inference from the corrected report: a reverse set difference was assigned an unmeasured explanation without following the actual table rows and source surfaces. A reproducible total could not establish that explanation. [Correction and commit body](https://github.com/eunomia-bpf/ebpfos/commit/b8c6a696), [whole retained form report](../history/retired-archive/history/retired-experiments/a-asm/SUMMARY-form-coverage.md).

## Options and trade-offs

Reporting table-minus-source separately from source-minus-table costs a small report join and accurately describes missing observations. Treating mnemonic overlap as complete lifting is cheap but ignores operand forms, flags and section semantics. Actual configured IR/MC decoding and stock controls require compiler work and preserve Linux meaning; the historical census can only help locate candidates. These reporting repairs change neither verifier authority nor runtime performance. [Correction and commit body](https://github.com/eunomia-bpf/ebpfos/commit/b8c6a696), [whole retained form report](../history/retired-archive/history/retired-experiments/a-asm/SUMMARY-form-coverage.md).

## Decision and rule location

The report now names source surfaces explicitly. [Design Compilation and Measurement](../../docs/design.md) requires generic instruction semantics and actual compiled/admitted results. The old inventory is retained as history, rather than an end-state acceptance count. [Correction and commit body](https://github.com/eunomia-bpf/ebpfos/commit/b8c6a696), [whole retained form report](../history/retired-archive/history/retired-experiments/a-asm/SUMMARY-form-coverage.md).

## Notice it early

For every coverage claim, state both sets and the direction of subtraction. Inspect at least one missing table row and one missing source instruction, then verify any claimed reason for absence against the actual form and configured source. [Correction and commit body](https://github.com/eunomia-bpf/ebpfos/commit/b8c6a696), [whole retained form report](../history/retired-archive/history/retired-experiments/a-asm/SUMMARY-form-coverage.md).
