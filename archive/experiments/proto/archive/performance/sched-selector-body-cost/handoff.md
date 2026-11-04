# U, V, P and RT

U: [shape.cpp](shape.cpp) supplies two measured forms on the complete object.
Run ordinary InstCombine/SimplifyCFG after iterator/access lowering first:
one redundant loop branch disappears, 391 →371 JIT bytes, no frame/spill
change, approximately 0.6–5.0 ns paired saving across these tree cases.
No nonnull/trusted assumption or verifier change is involved.

The second form moves the first source visit before iterator construction.
Exact shape: original predecessor → cloned header/read; source completion
joins the original final-result PHIs directly. Continuation constructs the
same three iterators with the same constants, then enters the original
back-edge check. Two PHIs at that check select original/first-visit previous
and next nodes. The exhausted-iterator result still uses the previous node;
normal completion uses the current node. Every later back edge, iterator
carry, destruction and existing NULL failure remains. No first source read is
repeated. The recognizer uses the single-pointer recurrence, source exit,
checked-read body and constructor/cleanup shapes, not a function name.

This saves another 10.3 ns on a one-node tree against cleanup. It raises JIT
size to 423 bytes and frame size 24 →32 bytes with one new eight-byte spill.
The largest tested tree loses about 2.2 ns. Prefer cleanup for long walks;
prototype rematerializing iterator addresses or shortening the new PHIs'
live ranges before adopting delayed setup generally. Do not hide the existing
iterator-exhaustion value just to drop the spill. Tails are not uniformly
better; [paired distributions](paired-incremental.csv) include all copies.

V: do not activate first/root/last selectors generally from these nonempty
results. Their retained IR has a terminal failure on the loaded NULL node
before the source nullable container-result select. That select should
return NULL for an empty tree. This is host source readback, not an empty-tree
KVM outcome. Preserve source guards when checking pointer arithmetic; do not
add a universal nonnull tag or drop real dereference checks. The prototype
keeps the current guard and excludes empty-tree execution explicitly.
[Domains](domains.csv), raw `empty-source-readback.txt.gz`.

V/U/P: five functions use saved-argument records and out-of-line checked BPF
read helpers. First/root/idle each call two such helpers; stop calls three.
Their caller machine bodies have zero inline read guards because the guards
are in the helpers, not because checks vanished. These are BPF calls, not
native Linux boundary calls. Recover source register interfaces and the real
pointer's checked type/extent/lifetime before inlining/removing those helpers.
The record is already built outside this timing window, so no measured gain
is assigned to its caller-side construction. [Physical/source interfaces](interfaces.csv).

Measured priorities across the available studies are evidence, not additive
percentages or a full workload-weighted ranking:

1. Historical real-task `cputime_adjust` has the largest controlled arithmetic
   excess: 182–198 ns versus 27–30 ns native; exact small arithmetic plus the
   original wide fallback reaches about 30.3 ns in
   [sched-cputime-body-cost](../sched-cputime-body-cost/README.md). Its protocol
   and newer WK transport refusal remain separate from this object study.
2. In the retained-object samples, the newly measured rightmost walk has up
   to about 89 ns excess. Iterator bookkeeping and a redundant per-visit
   branch are controlled here; late cleanup and delayed setup are both
   measured, with the latter's spill regression preserved.
3. Read/argument/check sequences leave roughly 7.5–10.6 ns gaps in selectors
   and 7–9 ns in the previous parameter readers. Register spills, source
   native calls and externally saved loop state are absent in those bodies.
   This narrows the cause but does not price each check independently.
4. [Eligibility arithmetic](../sched-eligibility-body-cost/README.md) separately
   measures carry reassociation removing two spills and exact-width guards.
   Spills alone save less than arithmetic specialization; a shorter JIT is
   not automatically faster. Here the newly introduced spill is a reason
   to retain the cleanup control, not to discard long-tree samples.
5. Earlier [completion/lock bodies](../sched-linked-state-cost/README.md)
   retain similar native/compiled costs with two native lock calls. Three
   of five native-call functions in this inventory are still untimed.
   Externally saved loop-state cost is not measured by these local iterators.

RT/P: `rt-context-01/peel.o.gz` is the exact changed native-entry-context
object, with 135 checked originals and all 842 writer rows. It admits at
15,503 processed instructions under the unchanged limit; only the rightmost
original computation changes. The five packet interfaces remain distinct
from native C entries, and the three empty-tree semantics still need V/U.
This diagnostic does not relax L1 prototype checks, publish entries or prove
whole-call drain. RT still owns one quiescent publication/rollback journal.
Its retained successful cohort has 87 cells, not 174 cells merely because the
later controller records 174 observers. P's callback-prototype comparison is
now present in the working source; its larger-set KVM result is not supplied
by this prototype. Timing coverage is 89/135 with every missing name listed
in [coverage.csv](coverage.csv); no complete dynamic ranking is claimed.

P's newly pushed [paired KVM follow-up](../../../../../../experiments/p-asm-files/entry-callback-layout-20261015.md) now confirms the 23 callback-layout preparations: **110 together, zero activated**. [PX2 journal reconciliation](../../native-abi/sched-callback-layout/followup.csv) matches every predicted name, with no new guest run. RT's preserved handoff image is `.build/p-entry-callbacks-20261015/image-controlled/`, bzImage SHA256 `b9ba9ecd07741973925fb246e171e46b6e3fcb3e6a83a666d002679be8caa31c`. Use RT's same entry object/authority/manager from [P's input table](../../../../../../experiments/p-asm-files/entry-callback-layout-20261015-inputs.csv). Publication and whole-call drain still belong to RT.
