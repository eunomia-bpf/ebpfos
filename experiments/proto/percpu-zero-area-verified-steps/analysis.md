# Skipped intervals and output writes, 2026-10-12

Raw: `results/proto-percpu-zero-area-20261012-preflight/` and `-01/` through
`-05/`. Execution and extracted case tables use `-04/`; complete independent
named loads use `-05/`. The previous populated-page search listed this next
question. Existing READMEs contain no measurement of this function's remembered
interval/tie/write behavior. Completed WK native-set failure ranking remained
pending; its active wave predates native lowering. No full batch is run here.

Linux `mm/percpu.c:1161` takes a bitmap, size, initial offset, requested length,
alignment mask and two output pointers, and returns an unsigned long. It aligns
the next free bit, returns an end beyond size on exhaustion, or searches that
candidate for an occupied bit. A rejected candidate is remembered only if
its free prefix is longer, or equally long and better aligned than the previous
interval. Offset zero replaces a nonzero equally long interval; an already
remembered zero offset prevents a tie replacement. Alignment can skip free
bits, so the source explicitly does not promise the global largest free region.

The root has no separate body in WK's linked module: selection retains the
actual missing-function diagnostic. The source wrapper includes unmodified
`mm/percpu.c` and retains the static function's address. Configured Clang
source compilation yields its seven-argument body; real `_find_next_bit` and
`_find_next_zero_bit` bodies come from WK's linked module. The configured
preprocessed source and both derived units remain compressed; no canonical
module, BTF or image is copied. This source root is a separately compiled
input, not a recovered WK own-body verdict.

Native code keeps the original body, helper calls and TZCNT instructions.
The observed clone inlines both helpers and records every source load/store.
It is checked against the original return and complete final source memory,
and its writes also match an independent bit-by-bit model. For eBPF, existing
saved assembly/cttz rules lower TZCNT, the same helpers inline, and source
accesses become checked private adapters. Every suspension compares the exact
native access prefix and the source memory after replaying that prefix's writes.
The write adapter permits only the two output words. No native function serves
a compiled call. This diagnoses control and scalar effects on private arrays;
it does not supply live allocator pointer or write authority.

There are three natural loops: allocation retry at depth one and two bitmap
word scans at depth two. The unchanged generic compiler cut removes all three
from each verification unit. Its record has 44 full-width cells/352 bytes,
including 38 spills; the fixture reserves more space without optimizing an
encoding. Scalar arguments remain unrestricted at capture. No inferred
Linux-wide bound, loop cap, handwritten replacement search or new operation
is introduced.

The unsplit control reaches 8,193 jumps at 68,736 processed instructions,
857 states and E2BIG; it never executes. Step/group loads accept at
99,692/99,755 processed instructions and 10,470/10,478 states, below the
unchanged million-instruction budget. Their loaded sizes are 540/603 BPF slots
and 2,649/2,934 JIT bytes. These work counts cover complete loads, including
checked observers; they are not root-only counts or runtime timings.

All 3,035 native original/clone/model checks pass. The native trace has
23,398 accesses: 22,934 reads and 464 writes, maximum 1,024 accesses per request.
There are 876 successful allocations and 2,159 beyond-size returns. Output
updates occur in 30 successes (70 stores) and 122 failures (394 stores).
The model observes 48 larger replacements, 36 zero-offset ties, 148
better-aligned replacements, 1,889 retained ties and 1,881 smaller rejected
intervals. Both increasing alignment and retention are exercised, including
word crossings, empty inputs, partial final words and starts at/past the end.
Initial best values are independent function inputs, not recovered caller facts.
Distinct outputs and small valid arithmetic ranges bound the execution claim;
aliasing and general unsigned-overflow behavior are not tested.

All 6,070 compiled comparisons pass with exact results, outputs, source bytes
and 46,796 ordered reads/writes. Every single-step allocation edge matches
its model retry count: 4,002 edges in 438 cases. Zero-bit word advances total
4,920 in 598 cases; set-bit advances total 150 in 78 cases. Every cut executes.
Single/group pending counts are 9,072/326, maximum 1,023/63. All 9,398 pending
prefixes preserve the distinct result sentinel until completion. Each completed
entry returns complete again without an access or record mutation; invalid
phase 99 returns invalid with the entire record unchanged.

The preflight compile omitted the kernel's `-fms-extensions`: four header
errors concern anonymous structure members/layout. Restoring that language
flag compiles unchanged source. Run one emits all three objects but its
controller fails `-Werror` on an unused diagnostic helper, removed before
execution. Run two passes 2,699 native/5,398 compiled comparisons, but no
case updates outputs and later succeeds. Run four adds that missing bitmap
pattern and produces the final comparisons above. The algorithms and cut
remain unchanged; run two is not added to the final comparison total.

Run three reloads run two's exact positive objects at log level six with
16-MiB storage. The syscall returns ENOSPC; its 16,777,215-byte log is saturated,
despite terminal success messages/statistics. It executes no source entry.
Run five reloads run four's exact positive objects on the same image with
64-MiB storage. Complete 37,860,925/37,872,560-byte logs name the step, group
and observers and reproduce all work/state/code-size counts. Only diagnostic
capacity changes; the verifier, budgets and bytecode do not. An initial extract
started before run five's output was unpacked and stopped on missing
`compiled/control.rc.gz`; extraction after completion reads the retained data
without another guest.

The CSVs are small and the raw artifacts compressed, including both source
forms, plugins, commands, stack reports, KVM serial and failed attempts.
The README identifies the actual dirty #63 image and LLVM 18.1.3. It is neither
pristine upstream Linux nor WK's current L1 image. These finite cases establish
the measured private behavior, not general equivalence, live locking or typed
storage lifetime. No product change, native registration, new KOperation,
whole-image result or timing improvement follows.
