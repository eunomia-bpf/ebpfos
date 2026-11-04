# Coupled bitmap-shift closure join — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**70/21,462 configured-image functions confirmed closure-complete (0.3262%; +3).**
Thirty-five successful pilot selections now supply 63,552 paired cases with
zero differences. Admissions remain restricted to checked private caller
contexts. Complete subsystem admissions and concurrent component switches
remain **0/0**; all-eBPF boot/BusyBox is untested.

U `28164341` supplies original `__bitmap_shift_left`, `__bitmap_shift_right`
and `__bitmap_complement` in one compiled fixture. Each is a source leaf;
the final graph and freshly loaded BTF retain all three plus
`write_closure_driver`, with no external source implementation, unresolved
indirect edge or substituted body. M2 independently loads the exact accepted
object (`ff64b475…`) on the saved canonical `2d3e88d9f` image in real four-vCPU
KVM. Raw stock statistics:

The separately identified execution bed is `e5604910b`, image SHA256
`171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca`.
Its verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
LLVM is 18.1.3. The canonical image remains
`/workspaces/canonical/20261006-2d3e88d9f/`; its saved IR/BTF/config/image
match, while its replaced ELF remains unsuitable for a new denominator.

| Source exit / code generation | Canonical stock outcome | Analyzed instructions |
| --- | --- | ---: |
| Original distance exit / default | Rejected upper-word read | 3,622 |
| Original distance exit / no LSR | Rejected lower-word read | 4,539 |
| Guarded coupled exit / default | Rejected upper-word read | 3,463 |
| Guarded coupled exit / no LSR | Admitted | 3,904 |

The new default control reports `value_size=144 off=144 size=8` and
`R4 max value is outside of the allowed memory range`. It adds one control
row (14→15), not three independent source failures. Old failure variants
remain in the ledger; repeated loads of one object are not additional rows.
All fifteen recorded context/object failures first fail at load.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-coupled-bounds-20261007.tar.gz (record)](../../archive/history/data/u-coupled-bounds-20261007.tar.gz.md), [results/m2-coupled-shift-round-20261007.tar.gz](../../results/m2-coupled-shift-round-20261007.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#coupled-shifts).
