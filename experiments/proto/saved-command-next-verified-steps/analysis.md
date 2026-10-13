# Preserve the position write before resumed table reads

`results/proto-saved-command-next-20261013-01/` retains compressed frozen sources,
the unchanged shared cut, scoped extraction, derived objects, commands and
separate native/eBPF KVM reports. Both four-vCPU, 1-GiB guests finish with zero
status. All 2,447 original and observed native calls match an independent scan
model in returned pointer and final position. Fresh input is restored between
original and observed calls. All 4,894 compiled comparisons preserve **398,374
ordered reads**, **4,894 writes**, results and every source byte outside the
position cell, zero errors. Pending prefixes retain the already incremented
position and unpublished result; done and invalid phases leave storage unchanged.
[Measurements](measurements.csv), [native histories](native-edges.csv).

WK `140427Z` records this loop-bound body on 841 overlapping BusyBox paths,
rejected at instruction 48 in its context. The private unsplit form rejects
at instruction 59 after 358 processed instructions and fourteen states.
Step/group admit after 367/430 instructions and 25/33 states. Named independent
checks include the primitive, grouped wrapper, checked reader and checked
writer. The limit remains 1,000,000. Their 209/272 BPF slots produce 1,104/1,389
JIT bytes. Both retain eleven full-width spills in 136 bytes; the 185,656-byte
map holds full source layouts and history. This measures acceptance and behavior,
not runtime cost or a different carried-state encoding. [Priority](priority.csv).

The README records the conditional edge and every saved cell. Each empty
slot advances the pointer four bytes and compares it with the sampled end
before pending. Resumption reads the next slot. The original position update
and global/table/count sampling occur once, before the loop. A native-history
parser checks exact offsets, widths, pointer values and read/write order. It
recovers 187,957 backedges and independently reproduces all pending counts,
while requiring exactly one scalar position write per original call. The
initial skip uses the old position even if increment wraps it to zero.
[Boundary](boundaries.csv).

There are 2,400 main plans crossing table lengths, initial pointers, position
values, sequence counts and match positions. Fifteen NULL-sequence plans use
a nonzero old position, so the source avoids the count read. Thirty-two duplicate
plans return the first valid slot or, after the initial skip, the last duplicate.
PID zero and high-bit PID controls each return a valid slot in eight plans.
There are 403 all-ones wraps and 403 signed-maximum crossings, all matching
original native bit patterns. Ninety-six empty tables and 1,437 initially
exhausted scans still perform the single write. There are 397 plans with
1,025 slots; the largest single-step call returns pending 1,024 times.
Coverage categories overlap. [Coverage](coverage.csv).

`results/proto-saved-command-next-inspect-20261013/` retains successful host-only
extraction, source-layout inspection and reduced original IR. The measured
runner repeats extraction and exact layout checks before either guest. It
retains the original global load: native uses external object relocation and
the observed load reads that actual pointer variable; eBPF uses its matching
private pointer cell. No global getter, native substitute body or new operation
is introduced. Inspection temporaries were removed after compression; canonical
IR, BTF and images were never copied. [Attempts](attempts.csv).

LLVM/Clang 18.1.3 and QEMU 8.2.2 use the existing GCC 13.3.0 Linux #63 dirty
diagnostic image, distinct from WK's L1 context. Unrelated module assembly is
removed during scoped reduction; the selected body has no assembly or external
callee. Verifier/JIT semantics and budgets stay unchanged. Trace-table
lifetime/concurrency, typed authority and compiled re-entry remain open.
No product change, native-set entry or KOperation, whole-image batch,
or original WK admission gain.
