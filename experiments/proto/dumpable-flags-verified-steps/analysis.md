# A compare/exchange tuple remains unsupported, 2026-10-12

Raw: `results/proto-dumpable-flags-20261012-preflight/` and `-01/` through
`-03/`. Run three supplies final compiler failures, original-native execution
and an uncut verifier load. There is no accepted or executed cut program.

This is the listed next BusyBox question. Completed WK `163930Z` records
`set_dumpable` compiled but rejected for a loop bound, blocking 846 unique
BusyBox paths. The newer native-set-aware failure ranking is pending. The
reach count is overlapping and predicts no isolated compiler gain. Existing
atomic-OR and inode-version READMEs cover different operations/setups, without
this real source aggregate passing through the common cut.

Canonical extraction retains the two original locked compare/exchange sites.
For valid requested values, the source preserves all but the low two flags
bits, replacing those bits with 0, 1 or 2. A failed comparison supplies the
old word for the next candidate; the code does not reload the initial word.
Its first read and CAS precede the loop. The loop header has a two-field PHI
whose success flag controls retry and whose old word controls the next update.
The selected source layout places the flags at byte 1,136.

The frozen, already landed assembly plugin reports two lowered sites and
zero unmapped instructions. It creates volatile seq_cst LLVM compare/exchange
operations while retaining the source `{i8,i64}` result. No new KOperation
or assembly rule is implemented. Standard `instcombine` changes the PHI to
`{i64,i1}` but retains an aggregate. Both derived units and optimizer logs
remain compressed.

The diagnostic observer runs on the source before wrapper argument capture.
It replaces the volatile load and atomic primitives with checked private
adapters. CAS returns the actual old word from a stock BPF atomic instruction;
equality supplies its strong-comparison result, and both results retain the
source aggregate construction. This is private map access, not a live flags
field permission. The native body uses its original assembly and no adapter.

Both unchanged-cut attempts return -6/SIGABRT with `Unsupported carried value`.
They each report one source loop and one aggregate PHI. The common compiler
demotes cross-block values/PHIs, then discovers an aggregate temporary where
its cell replacement supports only pointers and integers through 64 bits.
It never writes a cut module. The attempt therefore establishes a compiler
boundary, not a verifier rejection of an emitted step. No encoding refinement,
aggregate packing, new record shape or manual retry implementation is introduced.

The uncut diagnostic wrapper emits BPF, but the real KVM verifier rejects an
infinite loop at instruction 23 after 49 processed instructions, five states,
limit 1,000,000 unchanged. Its nullable record guard permits the source retry
to be reached in the independent global check. The load returns -22; its entry
never executes. There are zero compiled comparisons or resumed CAS observations.

The separate native guest runs 60 stable-input checks using twelve initial
flag words and five requested values. All 36 valid replacements and 24
invalid-value unchanged-word controls match the expected complete 8-KiB source
image, zero errors. The invalid controls concern the selected canonical body;
the experiment does not test warning side effects. There is no competing
writer or failed CAS schedule, so these checks cannot establish contention,
ordering or resumption behavior. They verify the original operation used as
the reference, without claiming a compiled replacement passed it.

Preflight records the successful lowering/optimizer comparison. Run one stops
before the intended cut: observing after cloning accidentally includes the
wrapper's ordinary argument load and produces `Unexpected source load`.
Moving observation before cloning exposes only the real source accesses.
Run two then obtains both aggregate refusals but its controller fails
`-Werror` for misleading indentation. Explicit loop braces repair the build.
Run three reproduces both refusals and finishes the two distinct KVM controls.
Every preparation failure remains retained; no earlier guest result is inferred.

Compiler/reader/controller snapshots, original/lowered/optimized IR, native/BPF
objects, image identities, KVM serial and verdicts remain compressed. The
README identifies the actual LLVM 18.1.3 and dirty #63 image, distinct from
pristine upstream and WK's L1 image. Live objects, write authority, concurrency
and legal compiled re-entry remain open. This completes a negative compiler
prototype for U, with no product change, native registration, new KOperation,
budget change, full-image batch or performance claim.
