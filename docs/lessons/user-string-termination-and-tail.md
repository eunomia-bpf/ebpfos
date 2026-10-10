# A bounded string length does not describe the whole destination

Returning the requested length does not distinguish a source NUL in the final
slot from truncation. Successful string copying also need not zero every byte
after the returned string. Those bytes matter when callers compare complete
buffers or use them as fixed-size map keys.

## What happened

The [PX3 syscall string prototype](../../experiments/proto/syscall-user-strings/README.md)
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
[163-row CSV](../../experiments/proto/syscall-user-strings/measurements.csv)
keeps full destination bytes, controlled NUL positions, statuses and observed
residency. Both components admit at 38 instructions / 194 JIT bytes, processing
40 instructions with stock limits. The native test image is Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63; GCC 13.3.0 / GNU ld 2.42,
Clang 18.1.3 O2/BPF v3, QEMU 8.2.2 KVM. The README states the wrapper,
context and output-guard observation limits.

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

## Decision and rule location

[Design P4](../design.md) owns preservation of source bytes and returns;
[the user-copy idiom](../idioms/user-copies.md) owns its compiler treatment.
This prototype changes no product policy or verifier rule.

## Notice it early

Compare complete initialized destinations, not only bytes through the first
NUL. Test the last allowed source NUL, unterminated input and equal strings
with different readable extents. Keep failed-prefix observations separate
from successful-tail behavior and from source-length claims.
