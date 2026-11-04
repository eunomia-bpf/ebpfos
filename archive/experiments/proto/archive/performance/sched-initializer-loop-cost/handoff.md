# U / V / P / RT handoff

U: the new measured transformation is ordinary fixed-trip-count loop
unrolling. Require ScalarEvolution's exact source trip count100, then either:

```text
for group = 0..24:
    execute the original iterations4*group through4*group+3 in order

or emit all original iterations0..99 in order

execute the original delimiter-bit and remaining initialization stores
```

Every iteration still writes both list links and clears its bitmap bit; the
delimiter bit100 is still set afterwards. Keep volatile/assembly barriers,
operation payloads and all source writes. There is no saved external state,
resume entry, new source precondition or iteration escape. Do not replace the
bit loop with a word store without a separate ordering/exclusivity proof.
The C++ pilot selects a measured function; product selection should use actual
trip count, effects and code-size cost, not its name. Unknown/count99 controls
refuse. Earlier121 groups save~15.6 ns for130 B; exact137 full expansion saves
26.56 ns,4,048 B more code,4.2% above native. A universal expansion policy is
not established, especially for a constructor unobserved after publication.

V: unchanged137 and full objects retain372 original source-write declarations
and all137 original GLOBAL bodies/18 support globals. Ordinary replacement
loads check156 functions at18,001/17,199 processed, budget1,000,000 unchanged.
No JIT/verifier change, bytecode hiding or missing-function native fallback.
Five actual C-constructed/real per-CPU fixtures match native; these are not
proofs for every workload input, caller lifetime or execution context.

V/U: deadline inlining initially refuses a real store at type60095/off96/8 B.
After actual source stores move into the caller, retain its prepared rows and
add exactly its final80/88/96 eight-byte writes, copied by source derivation,
not by a broad type grant. The source callee remains independently verified.
All other owners' declarations stay unchanged.359 rows admit in syscall and
replacement contexts, but removing this BPF call gives no reliable runtime
gain; do not adopt it as a demonstrated optimization.

P: bit clears are already direct native `btr` instructions in the existing
generic instruction path, not100 native calls. Both initializer forms have
zero spill slots, zero native calls and zero frame references. Their gap is
loop/address code, not activation or saved state. The source BPF NULL branch
remains. Hook removal's standard per-CPU helper and validity check also remain;
its~2.5 ns excess is distinct from a Linux source-function boundary call.
The two pure address classifiers'1–2 ns gaps likewise have no spills/checks/
calls to remove. Preserve the previous [wide arithmetic result](../sched-placement-linked-cost/handoff.md)
as the larger per-call gain on that separate timing cohort. This experiment
does not produce isolated spill/check/native-call prices or workload weights.

RT: the current primary baseline is your exact published closed-component ELF
`049b3d974c125d4455ee6a1c9b64665f71c270028ada9b5e10e4ede8f1d1eb18`,
native input`coherent-substrate-image`,372 rows. `shape ... full ...` preserves
all entries, their physical interfaces and global bindings; only the queue
initializer's instruction body changes. Other136 bodies/global references
match. Normal LLVM emission reorders five isomorphic BTF forward/tag records;
the complete type graph comparison and exact-original retiming are recorded,
without patching an executed object or bypassing checks. Use the same source
snapshot and normal llc recipe, then your ordinary load/context/preparation
checks and existing group journal. No new symbol or native binding is needed.

Your [published135-entry switch](../../../../../../experiments/rt-live/cohort-analysis.md) remains your
BusyBox/journal/rollback result. Our five diagnostic call sites add zero real
entries, and do not prove whole-task drain, physical retirement or a BusyBox
speedup. All five were already eligible bindings and unobserved in that
workload. Same-image controlled body timings can inform the compiler while
the real-path differentials remain a separate obligation.

Coverage is now107 historically timed names in137,30 untimed/132 not retimed
here. The new set adds further accounting/locking/task bodies. Returning
accounting and native-lock paths are useful next fixtures; the three always
trapping functions should not receive invented returning-call timings.

Finished raw output was removed after the measurement commit was pushed;
[retirement record](cleanup.md) retains the path, byte count and reader check.
