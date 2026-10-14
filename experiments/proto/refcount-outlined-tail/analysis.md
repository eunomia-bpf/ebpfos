# Measured result and scope

The concrete question is the cost of outlining the complete saturation/return
suffix of `refcount_inc_not_zero` after cutting its retry edge. WK `221458Z`
selects it as `verifier_limit` affecting 841 overlapping BusyBox closures;
current STATUS, its next layer, the older BusyBox worklist and existing
READMEs were checked first. The existing kobject prototype already measured
this acquisition-loop shape. This is a comparison of inline versus outlined
source tails, not another claimed loop-rule discovery or predicted WK gain.

`results/proto-refcount-source-20261014-preflight/` contains source-only,
single-body extractions of `refcount_inc_not_zero` and `try_get_uprobe`. Their
loops repeat the measured kobject acquisition shape. `results/proto-kernel-range-20261014-preflight/`
contains the source-only `do_kernel_range_flush` extraction: CPU alternatives
and a per-CPU assembly store make the complete body more than a range callback
loop. No effects were stripped to claim full-body execution. Neither preflight
ran KVM; their temporary work was removed and outputs compressed.

`results/proto-refcount-outlined-20261014-01/` freezes the first build. Inline
variants codegen, but outlining stops because LLVM `getExitBlocks` repeats the
same exit for different loop predecessors. The existing one-entry check needs
`getUniqueExitBlocks`. There is no native build or KVM execution in this
attempt. The correction changes selection of the suffix, not source control
flow or checker behavior.

`results/proto-refcount-outlined-20261014-02/` contains the first complete pair
of separate KVM boots. Existing MC lowering reports `changed=1 unmapped=0`.
The complete native source keeps its one volatile i32 load, one actual LOCK
CMPXCHG32 site and conditional volatile i32 saturation store. Ptrace injects
four-byte actor writes at a zero-instruction label and checks all 5,049
expected operands. Its eight-byte POKE preserves the neighboring four bytes,
including at the count address aligned only to four bytes. All original final
1,024-byte images and Boolean results match the observed native clone and the
independent model. The clone retains the actual source loads/stores/exchange.

Both guest controller receipts are zero. There are 540 native originals,
1,620 compiled comparisons and zero errors. The C++ controller checks every
pending/complete access prefix and input image, then checks complete/invalid
re-entry and the pending result sentinel. The independent Python report
reconstructs all 76,257 compiled events and full final images, plus all 9,288
pending records with 32 words each. One-step inline/outlined have 4,563 pending
returns each; sixteen-call outlined has 162. Coverage includes 54 initial-zero
exits, 135 failed-zero exits, 351 true returns, 120 saturation stores, 4,698
actor writes, 471 source writes and 4,563 native back edges. Successful
increments wrap in 12 cases and cross the sign boundary in 24; failed
observations change sign 1,716 times. All 180 four-byte-only-aligned cases
preserve adjacent bytes. This is finite staged interference, not simultaneous
SMP or live reference/lifetime coverage.

C++ splits only the failed-nonzero edge `%10 -> .preheader`. The returned old
word is copied into the retry PHI slot before phase/pending. Resume recomputes
the next wrapping increment from that value without a second initial read.
The exit PHI stays in the caller and selects zero on either zero exit or the
expected count on success. Outlining clones the remaining common-exit test,
saturation store and return blocks into a global function taking an i64
fixture address and i32 selected old word. This removes one cross-block exit
spill: 12 words/96 bytes become 11/88. The README maps every word and edge;
the source return and saturation behavior remain exact.

The uncut inline fixture rejects for an infinite loop at instruction 15 after
39 work, different from its historical full-run complexity failure. Inline
step, outlined step and outlined group admit at 746/754/807 processed
instructions, 481/482/545 BPF slots and 2,384/2,403/2,681 JIT bytes. Every log
retains the 1,000,000 work limit. Global checks explicitly include the step,
private atomic/access helpers and, when present, `refcount_finish` for any
arguments matching its two-scalar prototype. The small tail outline costs
8 more verifier instructions, 1 BPF slot and 19 JIT bytes. It is not a proof
work improvement. The fixed 14,368-byte fixture map includes excess frame and
trace capacity; the shorter record does not shrink this map. Load timings
are not used to infer performance. Outlining without a cut was not tested.

Both four-vCPU boots reuse `.build/wk-typed-store-20261014T092314Z/image/arch/x86/boot/bzImage`,
SHA-256 `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`,
Linux 7.1.8 #6, LLVM/LLD 18.1.3. This is WK `093522Z`'s image with approved
generic typed-pointer/global-contract extensions, not the historical full-run
image or a pristine upstream build. Normal verifier analyses, budgets and JIT
are unchanged. Exact sources, generic cut, existing MC plugin, selected
IR/objects, command receipts, serial/verifier logs, binary histories and raw
saved records are compressed. Canonical IR/BTF/images are reused in place;
temporary build/initrd work is removed. Ten CSVs total 87,857 bytes, each
below 1 MB. The report succeeds on its first extraction attempt.

For U, the useful shape is exit-PHI selection before outlining, exact source
widths, one entry to the closed suffix and a matching independently checked
prototype. Moving this tiny region does not improve proof work. Cutting gives
finite checked invocations without inventing a finite source retry bound.
Private encoded addresses establish no real typed-pointer or ownership
contract. Infinite interference, real runtime completion, legal live re-entry,
SMP, closure admission and WK replacement remain open. No product path,
native registration, KOperation, custom checker/interpreter/JIT/cache, weaker
check or whole-image batch was added. Original admission credit is zero.
