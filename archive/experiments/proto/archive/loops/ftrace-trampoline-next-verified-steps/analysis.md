# Preserve the containing entry across two returning hash walks

`results/proto-ftrace-trampoline-next-20261013-01/` retains compressed frozen
sources, the unchanged shared cut, scoped extraction, derived objects,
commands and separate native/eBPF KVM reports. Both four-vCPU, 1-GiB guests
finish with zero status. All 1,839 original and observed native calls match an
independent iterator/filter model. All 3,678 compiled comparisons preserve
**579,226 ordered reads**, returned addresses or NULL and complete source
bytes, zero errors. Every pending prefix matches native; done and invalid
phases leave storage unchanged. [Measurements](measurements.csv),
[native histories](native-edges.csv).

WK `140427Z` records this loop-bound body on 841 overlapping BusyBox paths,
rejected at instruction 42 in its context. The private unsplit form rejects
at instruction 48 after 62 processed instructions and six states. Step/group
admit after 411/474 instructions and 32/40 states. Named independent checks
include the primitive, grouped wrapper and checked reader. The limit remains
1,000,000. Their 305/368 BPF slots produce 1,583/1,868 JIT bytes. Both retain
nineteen full-width spills in 200 bytes; the 466,680-byte map includes source
objects and history. This measures acceptance and behavior, not runtime cost.
[Priority](priority.csv).

The README records every edge and saved cell. Outer advancement reads/checks
the next pointer before pending; resumption tests that saved next entry's
trampoline. The inner searches cut after comparing a mismatching IP and before
reading that entry's next link. The containing entry's cross-block copy keeps
hash success returning the right op and hash rejection advancing that same op.
A native-history parser checks query, links, trampoline gating, hash header
classification, bucket addresses, ordered entries and exits. It recovers
10,987/70,290/48,898 outer/positive/exclusion edges and independently reproduces
all pending phase counts, including the sixteen-call groups. [Boundaries](boundaries.csv).

There are 45 NULL exits, 45 end-marker exits and 1,749 matches. Ninety-six
plans start at a middle entry; the already eligible current entry is skipped
in every plan. Missing trampolines gate hash access in 1,446 cases. There are
1,249 serial-candidate histories and 336 histories taking all three backedges.
Forty-eight plans have 257 successors; 289 have 257 hash entries. Counts of one
with longer chains show count is an emptiness classification, not a loop bound.
Modified-empty and absent hashes retain source short circuits. Three duplicate
controls stop at the first matching key. The longest single-step execution
returns pending 1,553 times. [Coverage](coverage.csv).

`results/proto-ftrace-trampoline-next-inspect-20261013/` retains the preceding
host-only scoped extraction and layout/IR inspection, not a KVM verdict. The
measured runner repeats extraction with the same current scoped linker and
validates all layouts before running. The selected body calls only its actual
`hash_contains_ip` helper; native retains that call, observed/split forms inline
it. The unused global end-marker initializer is replaced by external native
object relocation and a corresponding private eBPF identity. Neither form
reads end-marker bytes, and both terminal identities are exercised.
[Attempts](attempts.csv).

LLVM/Clang 18.1.3 and QEMU 8.2.2 use the existing GCC 13.3.0 Linux #63 dirty
diagnostic image, distinct from WK's L1 context. Unrelated module assembly is
removed during scoped reduction; verifier/JIT semantics and budgets stay
unchanged. Live RCU lifetime, concurrent mutations, typed authority and compiled
re-entry remain open. There is no product change, new native-set entry or
KOperation, whole-image batch, or original WK admission gain.
