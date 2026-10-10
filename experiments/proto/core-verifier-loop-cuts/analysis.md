# Core loop shape and stock admission

The measured run is `results/proto-core-verifier-loop-cuts-20261010/`.
It contains four actual kernel bodies, three real arithmetic blocks,
nineteen stock load attempts and zero executed entries. All four guests use
`-enable-kvm`, one vCPU, 4 GiB RAM and the canonical image/BTF in place.
The serial banner is Linux 7.1.8 #10 SMP PREEMPT, built October 6 at
18:08:32 UTC. Clang reports 18.1.3; ordinary LLVM 18 BPF v3 code generation
and libbpf's C load API are used. Kernel source/product paths are unchanged
by this prototype. This measures source-derived controls, not a WK delta.

## Choosing the cases

Completed WK `results/wk-20261010T162136Z/per-function.jsonl.gz` reports
219 jump-complexity and 190 infinite-loop diagnostics. [Counts](wk-counts.csv)
separate named bodies from whole-load diagnostics: 39 jump failures and
187 infinite-loop failures have named rejections; 180 and three respectively
have no retained own-body verdict. Missing verdicts are not body rejections
or proof that the load stopped before the body. The original records and
cache origins of the 38 frozen CORE members are retained in
[wk-core-failures.csv](wk-core-failures.csv) and the run's small compressed
snapshot. Their 26 named rejections are all infinite-loop diagnostics;
twelve jump diagnostics have no retained body verdict.

`xas_find_marked` is the largest confirmed CORE body in these two clusters
(328 slots), followed by `xas_find` (178), `xas_find_conflict` (166) and
`anon_vma_interval_tree_iter_next` (156). `pgdat_balanced` (267) and
`__zone_watermark_ok` (156) test the allocation jump cluster with incomplete
historical attribution. `hrtimer_active` (74) tests a source retry, distinct
from a finite pointer walk. Existing U controls already tried mask-count
and bit-scan reformations on `hrtimer_bases_first`, with no admission;
this prototype does not repeat that experiment.

The [manual source-family labels](source-shapes.csv) cover all 38: thirteen
pointer walks, eight external retries, eight array/bitmap ranges, four
sentinel scans, two caller-length scans, one finite bitmask reduction, one
intentional park and one root with callee work but no natural IR loop.
Labels identify questions, not inferred invariants. The read-only C++
analysis materializes only these 38 canonical bodies and records 56 natural
loops; LLVM ScalarEvolution supplies four constant maximum counts, three
of them larger than two billion. Zero means no small constant maximum
reported, not proof of nontermination. Even the source-finite bitmask
case has no such ScalarEvolution count. No image-wide compiler batch ran.

## The transformations and results

`cuts.cpp` selects complete non-PHI/non-terminator basic-block payloads of
at least three integer instructions, at most five scalar inputs and one
escaping integer result. It excludes memory, calls, pointer arithmetic and
aggregates. Instructions are cloned in order into a noinline global,
return the original escaping value, and are replaced at the original
execution point with a call. The original CFG and all effects remain.
LLVM checks the resulting module. The three [cuts](cuts.csv) each take one
64-bit scalar; the two allocation cuts return 64 bits and the XArray cut
returns 32. Every other block stays intact. No cut matches the other two
roots. This is a conservative subset of boundary splitting, not a general
continuation compiler or an exhaustive search for an admitting shape.

[Code](code.csv) distinguishes eight-byte slots from decoded instructions
and reports static call/branch counts and compiler stack sizes. The
[lowered boundaries](boundaries.csv) retain each variant's IR counts. The XArray
caller shrinks 328→273 slots, while its complete load grows 348→353. Its
frame stays 64 bytes. Allocation cuts shrink the caller 156→135 slots,
grow the load 178→179 and retain its 24-byte frame. All cut frames are zero.
The three standalone globals admit at 15, 15 and 110 processed instructions.
No kernel root admits. The XArray loop still reloads parent/node/offset
state without a verified ranking relation. The timer's sequence-counter
spin/retry depends on changes outside the function; a source-numeric retry
bound is absent. Cutting arithmetic supplies neither missing fact.

Plain `loop-unroll-full` retains both allocation loops and the same emitted
code/proof counts. Enabling LLVM upper-bound unrolling with a maximum full
unroll count of sixteen and a compiler profitability threshold of 10,000
removes the inner three-visit loop, preserves early exits and leaves the
outer loop. These are compiler settings, not verifier limits or execution
caps. The root grows to 170 slots, and the load to 192. Processed work falls
323,447→81,955 and states 3,854→907; peak equals total in both. Both stop
at 8,193 pending jumps under the unchanged 1,000,000 work limit.

The canonical outer `for (o = order; o < NR_PAGE_ORDERS; o++)` converts a
32-bit unsigned input to a signed index. ScalarEvolution's maximum is
2,147,483,659, reflecting the negative-start domain. Native callers must
supply a valid allocation order and object; this bound does not establish
a valid native request with billions of accesses. Recovering real caller
and storage bounds is a separate compiler obligation. Adding a synthetic
guard or replacing the signed comparison would require a source-equivalence
argument; neither is done here.

## Attribution and retained failures

The first two `pgdat_balanced` objects contain a declaration of the real
allocation callee and fail libbpf open before verification. The follow-up
links the actual lowered `__zone_watermark_ok` body and its real read
helpers. Both resulting variants reach the jump limit at 143,376 processed
instructions and 1,560 states. No native provider or stub replaces work.

Seven 8 MiB logs saturate; their named validation prefixes are lost. The
diagnostic loader changes only storage to 256 MiB and reloads identical
objects for original allocation, linked `pgdat_balanced` and upper-bound
unroll. Logs retain 85,299,707, 58,935,568 and 16,939,258 bytes and independently
identify each named root's rejection. All three return E2BIG, versus ENOSPC
with the small buffer, with the same proof counts and terminal jump limit.
These paired load attempts establish attribution for those controls only.
They do not fill every historical missing WK verdict. All raw messages,
errno snapshots and [subprogram checks](subprograms.csv) remain; errno after
a successful load is merely the saved process errno, not an additional
failure. No accepted or rejected entry executes.

The first inventory attempt used WK's inventory mode, which materializes
bodies and writes a manifest instead of returning names on stdout. It was
stopped explicitly; its SIGTERM, 1,440,712 KiB peak diagnostic, partial
manifest and original script remain. `names.cpp` subsequently enumerates
the same prepared image lazily and materializes no bodies. Only four
explicit IDs are extracted and compiled; selected names are checked
against that image's inventory, avoiding original/prepared ID confusion.

## Boundary cost and next work

[Canonical edges](canonical-core-boundaries.csv) include predecessor PHI
inputs. `xas_find_marked` has 31 blocks, 51 edges, at most fourteen live
values/six pointers/87 packed bytes and 369 summed edge values. A store and
load per live edge value would mean 738 logical transfers across the static
CFG, not 738 executed operations. `data_push_tail` has an edge with twelve
values/eight pointers/96 bytes. A full split therefore needs state storage
and pointer contracts beyond the five BPF argument registers; packed bytes
exclude padding, dispatch fields and reference/context handling. Static
counts predict neither cycles nor a legal re-entry boundary.

The useful next questions are source-valid numeric bounds for allocation
and bitmap loops, structural progress for tree/list walks, and preservation
of retry state and lock/IRQ/RCU context for external retries. No measured
transformation here solves those obligations. The coordinator's canonical
list/tree writer study comes next and leaves the strict-store decision to U.
Small CSVs total 35,941 bytes; raw compiler stages, derived units, objects,
source snippets, full KVM logs and work archives remain compressed under
the cited run. Only archived scratch duplicates may retire after this
analysis and the CSVs are pushed.

Publication checks in `publication-checks.json.gz` reproduce all nine CSVs
byte for byte from the retained logs and report labels, match saved root
instruction counts to disassembly, and compare each large-log replay's
proof counts with its small-log counterpart. Published orchestration sources
are archived separately in `publication-sources/`; the original executed
versions remain alongside them. The snapshot/report plumbing was added after
the guest measurements and supplies no additional execution claim.
