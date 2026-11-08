# Private time outputs — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Two original canonical Linux `2d3e88d9f` / LLVM18.1.3 bodies compile, pass
the stock verifier and run together in a private compiled caller context.
Both have singleton source closures; neither depends on an external source
implementation. The C++ source/final graph reports, undefined-symbol report
and actual loaded BTF membership are retained with the result.

| Source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `set_normalized_timespec64` | 1 | 1 | 1 |
| `time64_to_tm` | 1 | 1 | 1 |

The existing C++ write-contract analysis records ten complete output fields:
two eight-byte `timespec64` fields and eight `tm` fields (seven four-byte
integers and one eight-byte year). It also records three local stack writes.
Original stores, normalization loops and function signatures remain. The
existing C++ signed-division lowering reports `changed=3 unmapped=2`; the
two remaining statements are the original empty tied-memory assembly in
normalization, accepted by LLVM's BPF backend without an x86 instruction or
native call. No new per-function rule or kernel service is introduced.

The fixture owns unpublished 16-byte and 40-byte objects with their exact
source BTF layouts and surrounding guards. For 512 seeds it invokes each
source export, retaining all bytes of its output, including calendar padding,
and the unused answer tail. Seconds range from -2,208,988,800 to
37,869,163,200. Nanoseconds include negative, subsecond and overflowing
values; four signed offsets span day boundaries. Actual bounded integer
construction is visible to stock caller-context verification. The unselected
object and both guards must remain unchanged. The native arm independently
checks nanosecond normalization by division/remainder and calendar field
ranges, then compares its original-source output with eBPF.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-time-write-closures-20261007.tar.gz (record)](../../history/data/u-time-write-closures-20261007.tar.gz.md), `results/u-time-write-closures-20261007`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#time-write-closures).
