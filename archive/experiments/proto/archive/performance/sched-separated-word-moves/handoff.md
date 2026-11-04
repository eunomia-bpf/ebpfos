# U, V, P and RT

U/P: `scan.cpp` extends the previous late rule to nonadjacent instructions in
one machine block. It finds five cputime projections versus four adjacent:
358→357 JIT instructions/1143→1138 bytes, preserving nine spill slots and
20 stack accesses. Vruntimes four matches and normalized code stay unchanged
at 185 instructions/686 bytes/two slots. This retains allocation and matches
one fewer cputime site than early selection, which previously added a spill.
No function names select the rule; no latency winner is measured.

Exact rule after register allocation, before emission and ordinary checking:

1. Require +alu32 and a full physical-register logical-right shift by 32 whose
   result and input are the same register R.
2. Walk backward within its block to the nearest definition or clobber of R,
   using TargetRegisterInfo aliases. It must be the matching full left shift
   by 32. Every intervening instruction must neither read nor modify any alias
   of R. Calls, terminators, inline assembly, debug observations and unmodeled
   side effects stop the scan. A regmask/partial-register clobber stops too.
3. Keep intervening instructions in place. Remove the left shift and replace
   the right shift with existing MOV_rr_32 on the low subregister, plus an
   implicit definition of the full zero-extended destination. No virtual value,
   block, frame object, load, store, call or source check is created.

The real extra window is `r7<<=32; r2<<=32; r7>>=32`. It becomes `r2<<=32;
w7=w7`. The scalar fixture has the analogous r2/r3 window. The ordinary MOV32
clears upper bits: logical_right_shift((x<<32) mod 2^64,32)=x mod 2^32.
The source register is read once and remains unmodified across the crossed
instructions. Memory operations retain their order and operands; independence
controls grant no pointer permission. The normal verifier checks every output.

Do not cross MOV_rr merely because it looks like a copy: LLVM 18 marks it
with unmodeled side effects. The initial control expectation was wrong;
34 final paired machine checks preserve that refusal, full/partial use and
clobber refusals, call/assembly barriers, and wrong/disabled-width refusals.
Use generated target enums in normal LLVM integration. This prototype's name
lookup and serialized machine file are diagnostics, not a product pipeline.

The remaining cputime r7 projection is bb.20→bb.36 with four incoming edges
at the right shift. A later rule must prove one reaching left-shift definition
and no intermediate observations/clobbers on every incoming path. This pass
has no cross-block proof. It removes no branch or fallback. The largest
instruction gap remains expanded arithmetic and retained checked accesses.
The longest counted two-divide path remains 266 instructions; counts do not
establish a timing or the few-ns target.

V: source memory operations, native calls, loop count, NULL/access failures
and divisor/high-word guards remain equal. Every machine opcode apart from
the selected shifts/moves stays equal. Three compiled scalar forms match
65,536 separate-native complete quotient/remainder records each, plus three
invalid fixture controls/all 32 normalization shifts; BTF is valid. This is
not a complete Linux scheduler-state differential. No memory/lifetime fact,
verifier rule or budget changes. Upstream-256-cap replay remains open.

RT: the two scan objects bind/update/restore together under BusyBox with one
journal, zero errors and six actual entry-byte matches. The 18 native caller
edges remain unchanged; a native entry still takes one bound JMP to JIT.
No per-call lookup, lock, counter or argument packet is added. These are two
members of your reported 139, with zero active-count/source-hit growth.
Whole-call quiescence and physical code retirement remain open. All matching
native/JIT/caller/callee instructions and exact edits are adjacent CSVs.
