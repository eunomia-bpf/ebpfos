# A bounded string length does not describe the whole destination

Returning the requested length does not distinguish a source NUL in the final
slot from truncation. Successful string copying also need not zero every byte
after the returned string. Those bytes matter when callers compare complete
buffers or use them as fixed-size map keys.

## What happened

The [PX3 syscall string prototype](../../experiments/proto/archive/native-abi/syscall-user-strings/analysis.md),
published in [7e279586](https://github.com/eunomia-bpf/ebpfos/commit/7e279586c84e9f78c5a31e56bf312e434e86d349),
executed 153 actual `gettid` entries in separate four-vCPU native/BPF KVM
guests on 2026-10-10. A native wrapper around exported `strncpy_from_user`
reproduces the unexported nofault wrapper's suppression and count/NUL rules.
Stock `bpf_probe_read_user_str` and fixed-length `bpf_probe_read_user` are the
compiled readers. Destination initialization is `0x55`, request size sixteen.

Both string readers return sixteen and produce identical output for a source
NUL at index fifteen and a source with no NUL in the requested range. Their
32 successful outputs agree byte for byte. However, fourteen of fifteen
equal-string comparisons between resident memory and a page boundary have
different complete destinations. Resident `aaa\0` zeroes bytes 4–7 while
leaving bytes 8–15 unchanged; the same string just before an unmapped page
leaves all bytes 4–15 unchanged. Both methods succeed and return four.

All fifteen boundary-NUL cases succeed for string copying while the fixed
reader faults. Removing the NUL makes both string readers return EFAULT;
native copying retains 120 prefix bytes over the fifteen cases, while the BPF
helper clears the whole requested destination. That repeats the existing
[prefix-loss fact](user-copy-partial-prefix.md), rather than adding a new
failure-atomicity rule. Untouched valid anonymous memory remains nonresident
and fails for all three nofault readers.

Evidence: `results/px3-syscall-user-strings-20261010-01/` retains compressed
execution and stock admission output. Its analyzed
[163-row CSV](../../experiments/proto/archive/native-abi/syscall-user-strings/measurements.csv)
keeps full destination bytes, controlled NUL positions, statuses and observed
residency. Both components admit at 38 instructions / 194 JIT bytes, processing
40 instructions with stock limits. The native test image is Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63; GCC 13.3.0 / GNU ld 2.42,
Clang 18.1.3 O2/BPF v3, QEMU 8.2.2 KVM. The README states the wrapper,
context and output-guard observation limits.

Only the native callback measures execution-context fields; the BPF CSV
fields are empty placeholders. Its nineteen failures are nofault observations,
not a claim that valid nonresident memory is inaccessible to Linux's faulting
copy path. Logged bytes 16–31 are compiler-folded sentinels in the BPF arm,
so they are not an independent overrun control. [Full observation scope](../../experiments/proto/archive/native-abi/syscall-user-strings/analysis.md).

## Root cause

`mm/maccess.c` caps the count result and inserts a final NUL on truncation.
`lib/strncpy_from_user.c` masks bytes after the first NUL within a copied word;
after a fault its byte path stops at the NUL without writing the remaining
tail. `kernel/trace/bpf_trace.c` clears the requested destination only on a
negative string-copy result. It does not normalize every successful tail.
These source paths explain the measured cases; they do not establish all
architectures or source-mutation interleavings.

## Options and trade-offs

Whole-buffer initialization belongs to a caller that requires canonical
padding. It cannot be silently added by a compiler when the source observes
the untouched tail. A caller needing to distinguish truncation must preserve
its actual source-side protocol; interpreting `length == size` as either
definite truncation or definite source termination loses one measured case.
Replacing string copying with a fixed-length read also adds observed failures
for valid boundary strings. Compiling Linux's actual copy/fault-recovery
closure remains more work than selecting a similarly named stock helper.

The existing string helper gives a compact stock-admissible control and
preserves this oracle's successful requested bytes, but its fault result
still loses Linux's copied prefix. A fixed reader has an equally accepted
program and fails fifteen strings the string reader can finish before the
boundary. Initializing every destination byte adds writes and runtime work;
it is appropriate only when the caller's actual source requests that padding.
Compiling the original Linux closure requires more compiler/fault-recovery
work under unchanged stock contracts and fits [Design P2–P4](../../docs/design.md).
No latency was measured, so equal 38-instruction sizes do not establish equal
cost. [Case and admission evidence](../../experiments/proto/archive/native-abi/syscall-user-strings/analysis.md).

## Decision and rule location

[Design P4](../../docs/design.md) owns preservation of source bytes and returns;
[the user-copy idiom](../history/idioms/user-copies.md) owns its compiler treatment.
This prototype changes no product policy or verifier rule.

## Notice it early

Compare complete initialized destinations, not only bytes through the first
NUL. Test the last allowed source NUL, unterminated input and equal strings
with different readable extents. Keep failed-prefix observations separate
from successful-tail behavior and from source-length claims.

## Related lessons

[Failed user-copy prefixes](user-copy-partial-prefix.md),
[user-memory residency and sleeping](user-memory-residency-and-sleeping.md),
[fault semantics](fault-semantics.md),
[store events versus final values](store-event-versus-final-value.md).

The October 12 [native-window selection/CSV](../archive/experiments/sc-static-calls/NATIVE-USER-WINDOW-20261012.md)
checks the stock alternatives before registration. `bpf_copy_from_user_str`
copies at most `dst__sz-1`, forces NUL and returns length including NUL;
the original `strncpy_from_user` returns length excluding NUL or the full
count on truncation. The probe-string helper also changes fault handling.
The declared native stage therefore retains the complete original window,
with an initialized destination covering its checked nonnegative count.
Neither a similar name nor optional zero padding establishes equivalent
partial-copy semantics.
