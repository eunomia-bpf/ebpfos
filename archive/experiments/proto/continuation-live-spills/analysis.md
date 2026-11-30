# Smaller records from read-before-overwrite analysis

Raw: `results/proto-continuation-live-spills-20261012-01/`. Frozen sources,
shared cut, selected IR, objects, complete byte streams, commands, stack
reports and guest/verifier logs remain compressed. One native and one separate
BPF KVM guest ran; both controllers returned zero on the first attempt.
The shared constructor's unused-main warning remains. Scratch is archived
and byte-checked before removal, after analysis and CSVs are pushed.

The twenty recorded root questions are complete. This addresses their
unmeasured record cost. The [block-boundary study](../../../../experiments/proto/archive/native-abi/core-verifier-size/analysis.md)
estimated traffic but implemented no split. The [nested `strcspn` cut](../archive/loops/strcspn-compiled-steps/analysis.md)
retained redundant cells; [first-match pointer steps](../../../../experiments/proto/archive/loops/strpbrk-verified-steps/README.md)
executed BPF with a 184-byte record. None measured this promotion. There is
no whole-image gain or new kernel-function credit.

The selected leaf comes from durable canonical
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`, read in place.
Linux's two scans, cached bytes and pointer/NULL return remain. Byte loads
use the preceding prototype's native observation hook and BPF nofault reader.
Native runs the original and observation clone on fresh fixtures; both
layouts are freshly built and executed in the same BPF guest. No earlier
oracle or verdict is reused.

The initial cut saves cross-block values, PHIs and header loads used by nested
blocks in seventeen spill cells plus six adapter words. For each cell, the new
C++ pass walks from every fresh/resumed switch destination through
successors until either a load of that cell or its first store. A load reached
first requires an incoming record value; a store kills that path's need.
Completed/invalid branches have no spill accesses. This is a conservative
control-flow analysis, without path-condition simplification.

A cell with no incoming read becomes a private i64 alloca. The pass requires
its address uses to be direct loads/stores; no address escapes. LLVM's
`PromoteMemToReg` then replaces the local memory with SSA values. The remaining
cells receive contiguous full-width record slots, and the debug description
is rebuilt for that actual smaller record. The CFG stays acyclic; loop cuts,
phase values, result publication and source byte-read calls are unchanged.
Record storage must remain compiler-private and disjoint from source objects;
these fixtures supply that separation.

[Layout](layout.csv) records all seventeen cells: nine become SSA, four need
incoming values on outer phase one (mask 2), four on inner phase two (mask 4).
None needs an initial value on the fresh path. Eight carried cells plus six
adapter words occupy 112 bytes versus 184, saving 72 bytes / 39.1%. No packing,
narrowing or cell reuse occurs. This is not a minimum: transition writes may
interfere even when cells are read on different resume phases.

| Layout / calls per entry | BPF slots / JIT bytes | Processed / states | IR load/store sites | Record bytes |
|---|---:|---:|---:|---:|
| Conservative / 1 | 180 / 978 | 266 / 20 | 32 / 28 | 184 |
| Conservative / 16 | 243 / 1,263 | 344 / 28 | 32 / 28 | 184 |
| Smaller / 1 | 164 / 846 | 243 / 20 | 16 / 16 | 112 |
| Smaller / 16 | 227 / 1,131 | 320 / 28 | 16 / 16 | 112 |

Sizes include diagnostic entry/reader code. Load/store counts are static IR
sites, not dynamic traffic or timing. Each form saves sixteen BPF slots and
132 JIT bytes; verifier work falls 23/24 instructions with unchanged state
counts. Step, reader and groups verify independently. Logs start `strpbrk_step`
with `mem_or_null` size 184 or 112; the extractor checks those actual bounds.
All processed limits remain 1,000,000. Step/group/entry stack usage is zero;
the reader uses eight bytes. The map remains 19,520 bytes with a 128-word frame.
No allocation or performance saving is claimed.

All 1,961 uninstrumented native results equal their observation clone and
an independent first-membership model. Every BPF layout/quantum gives 1,361
matching pointers and 600 NULLs, with 43,082 input reads and 420,488 accepted
string reads. All 7,844 comparisons preserve the complete ordered byte streams
and both full input arrays. Pointers are checked against each allocation's
base; cross-guest results use offsets, with a report-only NULL marker.

For each layout, one-step execution uses 458,425 pending returns and 464,308
test-run calls; sixteen-call groups use 28,336 pending returns and 34,219 calls.
Totals include completed/invalid phase checks. The paired layouts have identical
counts for every case. Pending leaves the result sentinel untouched; completed
and invalid phases preserve the entire map and add no reads. The longest
case has 261,634 byte events and 261,631 pending single steps. The existing
1,000,000-entry controller timeout is diagnostic only and is not reached.

The unchanged corpus covers empty strings, guarded NULL arguments, reordered
accepted bytes, repeated scans, all byte values, embedded NULs and seeded
cases through 8,191 bytes. The extractor checks cached-byte read ordering,
all four BPF traces, absolute pointers and phase behavior.

LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. Both guests use
Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0, built October 3. Stock
diagnostic image: `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This differs from WK's current L1 context. Native executes in guest userspace;
BPF executes in test-run context. No verifier, kernel or product change is made.

Finite comparisons are not an all-input proof. Source strings remain stable;
encoded pointer cells and nofault reads do not establish typed source authority,
extent, lifetime or Linux fault behavior. General aliases and concurrent source
mutation are untested. CPU/context retention and compiled re-entry remain open.
The next compiler question is storage sharing based on actual interference,
including values used while transitioning between resume phases.
