# Sysfs string equality: retain the prefetched byte

## Question

Can the existing generic loop cut admit canonical `sysfs_streq` while
preserving its next-left-byte read before the back edge and its conditional
newline tail reads after the scan exits?

Completed WK `wk-20261013T025513Z` records an own-body `loop_bound` rejection.
Its BusyBox closure table places this function behind 843 overlapping paths.
The recorded chain starts at traced `kmem_cache_alloc_noprof` (1,089 events),
through initialization and workqueue registration, ending
`workqueue_sysfs_register -> wq_affn_scope_store -> sysfs_streq`.
[priority.csv](priority.csv) retains every edge. This is a closure path through
callback alternatives, not evidence that this chain executed during the trace.
The 843 paths are neither dynamic callee counts nor predicted admission gains.
No earlier prototype README measured this function.

## Small setup

Extract just this canonical leaf from
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`. It has no ordinary
callees. [shape.cpp](shape.cpp) keeps the original body for native execution,
creates an observed clone, and uses the unchanged
[generic back-edge cut](../integer-parser-verified-steps/shape.cpp) for BPF.
LLVM transformations and the libbpf controller are C++; Python prepares
runs and extracts reports. No product pass, record encoding, KOperation,
verifier or image change is made.

The 2,657 private fixtures include every ordered pair of eight tails:
empty, newline, two newlines, `x`, `y`, carriage return, carriage-return/newline
and newline/`a`. Common prefixes cover 8/16/32-byte boundaries and lengths
through 2,047, with aligned and unaligned starts. All 255 nonzero byte values
are tested, including newline as a prefix byte. There are 36 mismatches at
the first, middle or last prefix byte and fifteen aliased input pairs.

The independent model compares whole byte strings using three alternatives:
equality, left equals right plus one newline, or right equals left plus one
newline. It does not reproduce the source scan or its conditional tail loads.
The real native body and observed clone run in one KVM guest; the admitted
BPF entries run in a separate KVM guest using the saved oracle. The controller
uses libbpf's C API and `BPF_PROG_TEST_RUN`. No native call supplies compiled
equality results.

The private access adapter checks and records each source byte load's offset,
width and value. Every entry's read prefix must match native observations;
result, final input bytes and continuation reentries are checked too. Scalar
addresses into bounded private buffers establish this fixture's contract,
not live kernel pointer lifetime or authority.

## Exact transformation for U

Label original blocks before cloning. The sole cut is **original block 10,
`sysfs_streq.bb.2`, to original `.preheader`, `sysfs_streq.bb.1`**.

Before this edge, the source has compared the current bytes and found them
equal, advanced both pointers by one, **read the next left byte**, and tested
that byte nonzero. Save both advanced pointers and this cached byte as the
header PHIs' incoming values, together with the original arguments and all
cross-block exit values. Execute the predecessor stores, set phase 1 and
return pending. Resume directly at `bb.1`: read the right byte at the saved
right pointer and compare it with the **saved** left byte. Do not reread the
left byte, restart the initial guard or advance either pointer again.

The next-left-byte NUL branch is a forward exit, not a pending return. Its
`bb.3` join reads the corresponding right byte once and passes both pointers,
left zero, right byte and left-zero flag to the common exit. A mismatch at
`bb.1` passes the already read bytes and current pointers directly to that
same exit. Preserve these paths and their following conditional reads:

| Original blocks | Tail behavior |
|---|---|
| `.loopexit` (`bb.4`) | Compare the cached exit bytes; equality returns true without another load. |
| 24/27 (`bb.5`/`bb.6`) | If left ended and right is newline, read right at offset +1 once and accept only NUL. |
| 31/33 (`bb.7`/`bb.8`) | Otherwise, if left is newline, read left at offset +1 once, then test that byte together with the cached right byte for zero. This read still occurs when right is a nonzero mismatch. |
| 38/39 (`bb.9`/`bb.10`) | Keep the original false/true return joins; zero-extend the Boolean result into the existing result cell. |

The unchanged record uses **32 full-width 64-bit cells / 256 bytes**,
including 26 spills. One source loop becomes zero loops in the returning step.

| Cells | Contents |
|---|---|
| 0–1; 2–3 | Original left/right arguments; unused reserved arguments |
| 4; 5 | Phase (0 start, 1 resume, 2 complete); final Boolean as 0/1 |
| 6–13 | Eight original cross-block values: arguments, cached bytes and advanced pointers |
| 14–16 | Header PHIs: cached left byte, current right pointer, current left pointer |
| 17–18 | Left-NUL forward exit's two pointer PHIs |
| 19–23 | Common exit PHIs: left/right pointers, left byte, left-zero flag, right byte |
| 24 | Final Boolean return PHI |
| 25–31 | Seven generated cross-block PHI reloads, from cells 16, 15, 23, 22, 21, 20 and 19 |

[saved-values.csv](saved-values.csv) gives every exact definition and PHI
incoming value; [source-values.csv](source-values.csv) retains the surrounding
instructions and [boundaries.csv](boundaries.csv) records the edge.
The carried-state representation is unchanged.

Step status is 0 pending, 1 complete, 2 null record or invalid phase. Pending
returns leave cell 5 untouched. Completed/invalid reentries perform no reads
or mutation. The sixteen-call form makes at most sixteen ordinary finite
step calls per entry and stops on completion/invalid status. It adds no
source-work cap. The 32,768-entry driver and 8,192-load observation ceilings
fail instead of publishing a shortened result.

## Result and what it teaches

| Form | Load | Processed instructions / unchanged limit | BPF instruction slots | JIT bytes | Comparisons | Pending returns |
|---|---|---|---|---|---|---|
| Uncut observed body | Rejected: 8,193 jumps too complex, load -7 | 204,831 / 1,000,000 | — | — | 0 | — |
| One returning step | Accepted | 290 / 1,000,000 | 219 | 1,249 | 2,657 | 142,614 |
| Up to sixteen calls | Accepted | 376 / 1,000,000 | 282 | 1,534 | 2,657 | 8,174 |

Both global steps verify independently; the global sixteen-call group also
verifies independently. All **5,314 compiled comparisons** match separate
Linux execution and its ordered read prefix: **587,594 source byte loads**.
Both forms return pending and resume through real BPF entries. Maximum pending
counts are 2,048 / 128; maximum reads are 4,100. Each form returns true for
1,021 inputs and false for 1,636. Result, input-byte, access, test-run,
pending-result, completed and invalid-phase errors are zero.
[measurements.csv](measurements.csv), [coverage.csv](coverage.csv),
[native.csv](native.csv) and [cases.csv](cases.csv) retain those results.

The compiler must carry a value already read on the latch, not merely the
traversal pointers. Moving that read onto resumption changes the source access
order and, for mutable inputs, when the byte is observed. The post-loop
conditional reads belong to the original exit graph; they must not be
replaced by a normalized string comparison. Empty equals one newline, and
one newline equals two newlines, but empty does not equal two newlines.
[tail-results.csv](tail-results.csv) records all 64 ordered tail pairs and
their exact read sequences. For newline versus `x`, the source still reads
the byte after the left newline before returning false; the compiled forms
preserve that read.

WK's `loop_bound` stop and this adapter/image's jump-complexity stop are
distinct measurements. The experiment establishes acceptance and execution
of these observed transformed forms, not admission of WK's original typed
body or a full-image gain. Stable private buffers do not establish live
pointer bounds/lifetime, caller context, continuation placement, runtime
reentry or component replacement.

Clang/LLVM 18.1.3 targets BPF v3. Both guests use existing Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, image SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This dirty diagnostic image is distinct from WK's current L1 image and
pristine upstream. Verifier analyses, JIT and budgets remain unchanged;
[context.csv](context.csv) records actual identities. No KOperation is added.

## Evidence and reproduction

[analysis.md](analysis.md) and [inputs.csv](inputs.csv) cite compressed raw
`results/proto-sysfs-streq-20261013-preflight/` and
`results/proto-sysfs-streq-20261013-01/`. The first execution pair completed
without a source, controller, object or reporting repair. Canonical whole
IR, BTF and images are reused in place; no whole-image batch is run.

```sh
python3 experiments/proto/archive/loops/sysfs-streq-verified-steps/run.py --out results/proto-sysfs-streq-rerun
python3 experiments/proto/archive/loops/sysfs-streq-verified-steps/extract.py --raw results/proto-sysfs-streq-rerun --preflight results/proto-sysfs-streq-20261013-preflight
```

The runner accepts `--source` for a compressed selected-leaf bitcode file.
The saved-value map is reporting code; it does not change executed objects.
