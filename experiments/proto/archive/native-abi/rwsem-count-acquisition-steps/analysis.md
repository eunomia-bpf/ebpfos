# Measured result and scope

Current WK `163005Z` rejects `down_read_trylock` for `loop_bound` on 125
 overlapping BusyBox paths. Current STATUS blockers/next layer and 631
prototype READMEs were checked first. The earlier source-only preflight
found four missing preemption/current-task bindings and ran no KVM; its raw
`results/proto-down-read-trylock-20261014-preflight/` is already cited by the
inode-query analysis. This experiment answers the narrower compiler question
of preserving the actual count loop's failed-observation exits. It does not
repair, verify or execute the complete `down_read_trylock` body.

C++ splits the source entry before its original volatile i64 load and clones
that suffix plus the two loop blocks. The full caller's original success
`.bb.3` and failure `.bb.4` destinations become region returns 1/0. The source
mask, `add nuw i64 old,256`, actual exchange and both old-word tests remain.
The preemption prefix, current-task/owner success block and common preemption/
scheduling suffix stay outside the selected region, as recorded in region.csv.
Their effects and execution context are still full-function obligations.
No substitute primitive or missing binding is supplied.

`results/proto-rwsem-count-20261014-01/` stops before compilation because the
historical row has a different cause. Selection switches to the current
scoped row, rather than crediting its old failure as loop evidence.
`results/proto-rwsem-count-20261014-02/` emits all count forms, but their module
still retains unrelated task/global initializer graphs. They create undefined
native-link references to `init_top_pgt`, `init_stack`, `do_no_restart_syscall`
and `__top_init_kernel_stack`; there is no KVM run. The isolated region has no
reachable global accesses. Internalizing initializer definitions in that
selected module allows ordinary global DCE to remove the unused graph.
Actual referenced source data must remain in any broader extraction.

`results/proto-rwsem-count-20261014-03/` contains the first KVM pair, both
controller receipts zero. The existing MC pass reports changed=1/unmapped=0.
Native executes the original selected region with a real volatile read and
LOCK CMPXCHG64; ptrace inserts full-width interfering stores and checks all
6,642 expected operands. Its observed clone retains those operations and
must match the original/model before supplying the oracle. The compiled guest
runs 2,304 comparisons against 1,152 original executions, zero errors.

The independent report reconstructs all 67,428 compiled events, entire
2,048-byte final input images and 6,210 pending frames with 32 words each.
The controller checks every pending/complete trace and memory prefix, pending
result markers and complete/invalid re-entry. Native sees 504 initial blocked
exits and 270 failed-observation blocked exits, with 378 successful writes,
6,264 actor writes and 5,994 source back edges. In 135 failed exchanges the
writer sets bit63. In 243 successes the increment preserves nonzero allowed
low flags. Thirty successful increments set bit63: source checks old, not
desired. These are real source-region results over diagnostic counter states,
not a claim that live Linux can accumulate that many readers.

The source mask is 0x8000000000000007. A reachable header old word is below
2^63, so adding256 satisfies retained nuw yet can cross the signed boundary.
A failed observation with any mask bit finishes false without a source write.
Only the allowed-observation edge is cut; its returned i64 is copied into
header word9 before phase1/pending. Resume recomputes old+256 from that word,
without reloading the initial count. Four conservative spills make an80-byte
record. The README enumerates every slot, branch and source-region boundary.
No finite total retry bound is inferred under arbitrary external interference.

Uncut count code rejects for an infinite loop at instruction27 after56 work.
One-step/group independently admit at383/440 work,233/296 BPF slots and
1,211/1,489 JIT bytes, unchanged1,000,000 limit. Their pending totals are
5,994/216 and maxima31/1. The15,392-byte private map is not record size.
The full caller's selected WK failure and these fixture verdicts have distinct
contracts; no full-function or isolated WK gain is claimed. No timing result.

Pruning the unrelated initializer graph leaves all14 compared native/BPF
instruction sections and symbolic relocation tables identical. An initial
raw-byte relocation comparison stops because pruning renumbers ELF symbols;
comparing symbolic target names/offsets/addends succeeds without a compiler
or guest change. Exact inputs, failed attempt and normalized comparison are
retained. A changed relocation symbol number alone is not a changed call.

The same existing WK093522Z image is reused in both four-vCPU boots, SHA-256
2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd,
Linux7.1.8#6 and LLVM/LLD18.1.3. Existing approved generic checker extensions
remain; normal verifier semantics, budgets and JIT are unchanged. It differs
from current WK's scoped image and pristine upstream. Frozen sources, existing
MC plugin, selected source/IR/objects, commands, serial/verifier logs, binary
histories and saved records are compressed; canonical IR/BTF/images stay in
place and temporary work is removed. Every committed CSV is below1 MB.

The useful compiler facts are failed-observation testing before the cut,
full-width mask arithmetic and preserving the source old/new distinction.
Live semaphore ownership, all surrounding preemption/owner effects, valid
same-context resumption, SMP ordering and compiled runtime completion remain
unmeasured. No product path, native registration, KOperation, custom verifier/
interpreter/JIT/cache, weaker check or whole-image run was added. Admission
and execution evidence applies only to the selected count region.
