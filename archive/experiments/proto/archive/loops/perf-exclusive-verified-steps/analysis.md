# Keep repeated CPU reads behind the sampled unit identity

`results/proto-perf-exclusive-20261013-01/` retains compressed frozen sources,
the unchanged shared cut, scoped extraction, derived objects, commands and
separate native/eBPF KVM reports. Both four-vCPU, 1-GiB guests finish with zero
status. All 2,083 original and observed native calls match an independent
conflict model. All 4,166 compiled comparisons preserve **229,436 ordered
reads**, booleans and complete source bytes, zero errors. Every pending prefix
matches native; done and invalid phases leave storage unchanged.
[Measurements](measurements.csv), [native histories](native-edges.csv).

WK `140427Z` records this loop-bound body on 841 overlapping BusyBox paths,
rejected at instruction 64 in its context. The private unsplit form rejects
at instruction 59 after 122 processed instructions and twelve states.
Step/group admit after 235/291 instructions and 18/25 states. Named independent
checks include the primitive, grouped wrapper and checked reader. The limit
remains 1,000,000. Their 178/241 BPF slots produce 940/1,225 JIT bytes. Both
retain ten full-width spills in 128 bytes; the 438,568-byte map holds source
objects and history. This measures acceptance and behavior, not runtime cost
or a different carried-state encoding. [Priority](priority.csv).

The README records the conditional edge and every saved cell. A nonconflicting
candidate reads its next link and checks the head before pending. Resumption
reads the next event's unit; matching units read candidate CPU and then query
CPU again. The cached query CPU address survives, but its sampled value does
not. A conflict returns false before a next-link read. A native-history parser
checks the exact field offsets, widths, pointer identities, CPU bits and read
order; it recovers 36,909 backedges and independently reproduces all pending
counts. Source `-1` compares with all-ones 32-bit bits; other negative CPU
values remain ordinary equality operands. [Boundary](boundaries.csv).

The 1,029 one-event plans cross seven capability masks, seven query CPUs,
seven candidate CPUs and three unit identities. Forty-nine empty-list and
21 gated NULL-context plans exercise the entry shortcut. Nine hundred longer
plans mix same/distinct/NULL unit pointers and early/middle/late conflicts.
Eighty-four self-candidate plans put the queried event in the list itself;
all conflict. There are 201 plans with 257 entries, including 39 successful
full scans. The longest single-step execution returns pending 256 times.
There are 483 nonexclusive completions, which read only query unit and its
capabilities. Unit mismatch occurs in 824 histories and gates both CPU reads.
Repeated query CPU reads occur in 288 histories. Coverage categories overlap.
[Coverage](coverage.csv).

`results/proto-perf-exclusive-inspect-20261013/` retains host-only scope/layout
inspection. Its first extraction requested `exclusive_event_match` as a
separate definition and was refused because that helper is already inlined
in the canonical root. The corrected one-member extraction exposes the
complete original body and source record layouts. The measured runner repeats
that extraction with exact layout checks before either guest. No failed or
host-only attempt receives a KVM verdict. Inspection temporaries were removed
after compression; canonical IR, BTF and images were never copied.
[Attempts](attempts.csv).

LLVM/Clang 18.1.3 and QEMU 8.2.2 use the existing GCC 13.3.0 Linux #63 dirty
diagnostic image, distinct from WK's L1 context. Unrelated module assembly is
removed during scoped reduction; the selected body has no assembly or external
callee. Verifier/JIT semantics and budgets stay unchanged. Context mutex/list
lifetime, concurrent mutation, typed authority and compiled re-entry remain
open. No product change, native-set entry or KOperation, whole-image batch,
or original WK admission gain.
