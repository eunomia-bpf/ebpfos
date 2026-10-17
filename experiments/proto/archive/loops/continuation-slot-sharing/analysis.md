# Storage sharing must include later uses and transition stores

Raw: `results/proto-continuation-slot-sharing-20261012-01/`. Frozen sources,
shared cut, selected IR, objects, complete byte streams, commands, stack and
guest/verifier logs remain compressed. One native and one separate BPF KVM
guest ran; both controllers returned zero on the first attempt. The shared
constructor's unused-main warning remains. Scratch is archived and checked
before removal, after analysis and CSVs are pushed.

This answers the next question in [record compaction](../../../continuation-live-spills/README.md).
That experiment leaves eight distinct carried cells. Earlier READMEs measured
no interference-based sharing. The baseline and shared forms are rebuilt and
executed here, with no oracle/verdict reuse. The leaf is extracted from durable
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`, read in place.
No whole-image gain follows.

The source captures the accepted pointer and first byte before its outer input
scan. Only outer entries directly read those values, but later outer visits
still need them after inner returns. The outer header also copies input state
to cells used by inner entries. Shared storage must preserve an old value
until its last use.

The C++ pass works on the existing acyclic cut, after temporary-cell promotion.
For analysis only, it connects each pending return to the header identified by
its stored phase. Backward cell liveness reaches a fixed point on that graph.
Loads add a live cell; stores kill its old contents. Simultaneously needed
incoming cells interfere. Each store also interferes with every other cell
live after that store, including when the newly stored value is itself dead.
The latter rule prevents an unnecessary write from destroying a needed value.

Greedy coloring processes the most connected cells first. Different colors
are enforced for interfering cells, then become full-width i64 slots. Source
instructions, cuts and phase values remain unchanged; debug descriptions use
the actual bounds. Cell addresses cannot escape and storage is compiler-private,
disjoint from source objects here. Analysis edges are not emitted into BPF.

[Layout](layout.csv) shows eight cells using six colors, plus six adapter
words: twelve words / 96 bytes versus fourteen / 112. Cells 8/10 share one
slot, and 9/12 share another. The accepted-pointer and initial-byte cells 6/7
are directly read on phase one (mask 2), but are live on both phases (mask 6).
The second phase has six simultaneously needed cells in this conservative
graph. This is not a proof of the minimum source representation.

[Interference](interference.csv) records all 28 pairs per sharing strategy.
Phase-only coloring uses four colors / 80 bytes and joins interfering pairs
6/10, 7/11 and 8/12. The first two lose later outer values. For 8/12, a
store of the input pointer into cell 12 precedes the last load of the input
byte from cell 8. Sharing replaces that byte with pointer bits. This differs
from the later-use conflicts.

| Layout / calls per entry | Record bytes | BPF slots / JIT bytes | Processed / states |
|---|---:|---:|---:|
| Distinct / 1 | 112 | 164 / 846 | 243 / 20 |
| Distinct / 16 | 112 | 227 / 1,131 | 320 / 28 |
| Interference / 1 | 96 | 162 / 838 | 241 / 20 |
| Interference / 16 | 96 | 225 / 1,123 | 316 / 28 |
| Phase-only negative / 1 | 80 | 163 / 842 | 242 / 20 |

All five admit with named independent step/reader/group checks and explicit
record bounds 112/96/80. Processed limits remain 1,000,000. Correct sharing
saves sixteen record bytes, two BPF slots and eight JIT bytes per form.
Static IR load/store sites stay 16/16; backend work decreases. Counts include
diagnostic code, with no timing claim. Step/group/entry stack use stays zero;
the reader uses eight bytes. The 19,520-byte map stays unchanged, so no total
allocation saving is measured.

All 1,961 native original results equal the observation clone and independent
model. Each correct form returns 1,361 matches / 600 NULLs and preserves
463,570 reads: 43,082 input and 420,488 accepted bytes. All 7,844 comparisons
retain full read order and both arrays. Single steps/groups use 458,425/28,336
pending returns per layout, identical per case. Pending retains the sentinel;
completed/invalid entries preserve state and add no reads.

The [negative control](negative.csv) completes all four selected cases without
faults, input writes or timeouts. It returns input offset zero in every case:

| Input / accepted | Native result | Phase-only result | Read trace |
|---|---|---|---|
| `a` / empty | NULL | offset 0 | differs |
| `ab` / `b` | offset 1 | offset 0 | differs |
| `ab` / `ba` | offset 0 | offset 0 | extra accepted-byte read |
| `xyQ` / `Q` | offset 2 | offset 0 | differs |

Three pointers are wrong; four traces differ, totaling ten error flags.
These controls exercise multiple conflicts together, without isolating later
uses from the earlier store. The 64-entry negative timeout is not reached.
Correct forms retain the preceding corpus through 8,191 bytes and a diagnostic
1,000,000-entry timeout; the longest needs 261,631 pending single steps.

LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. Both guests use
Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0, built October 3. Stock
diagnostic image: `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This differs from WK's current L1 context. Native runs in guest userspace;
BPF runs in test-run context. No verifier, kernel or product change is made.

Finite comparisons are not an all-input proof. Encoded pointer cells and
nofault byte reads do not establish typed source extent, authority, lifetime
or Linux fault behavior. Source strings stay stable, with no source/record
aliasing. CPU/context retention and compiled re-entry remain open. The next
question is copy coalescing: prefer shared storage for same-value copies
without joining interfering cells or changing the six-cell footprint.
