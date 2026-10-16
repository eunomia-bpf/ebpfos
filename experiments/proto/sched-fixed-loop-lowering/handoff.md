# RT / U / V / P

U: existing finite-effect unrolling now has a late four-iteration mode.
ScalarEvolution must establish the exact source trip count; divisibility and
small single-block store-loop checks control code growth. No Linux names,
bounds guesses or runtime remainder. Keep source optsize, explicit no-unroll,
optnone/minsize, every volatile store and bit operation. Only a matched loop
gets canonicalization/InstCombine/SimplifyCFG; unselected pointer SSA stays.
Already-unrolled metadata prevents repeated expansion. One actual match:
init_rt_rq100 source iterations→25 groups of four, then unchanged final writes.

V: no new pointer facts, field grants, private source storage or operation
contracts.372 original writer rows,137 original globals and five support
functions remain. All six complete-object load requests pass on the retained
image. Atomic/volatile/order controls and the existing full-mode regression
pass; these are separate from Linux source-state differential coverage.
Source bit operations remain indivisible instructions; do not lower them to
interruptible read/AND/write merely to avoid current instruction ABI costs.

RT: grouped.o is emitted by run.py from your retained component and the exact
previous composed baseline. Current SHA is in identities.csv. It has143 JIT
functions/23344 JIT bytes, and keeps the same135 supported entries. Your
existing one-group/one-journal BusyBox switch passed, observers0/errors0,
540 entry/prefix matches. No active-count increase or new source hit count.
The only native caller is boot-time sched_init, so this is not a demonstrated
BusyBox hot-path speedup. Rebuild after raw retirement; keep the existing
immutable graph, external quiescence and rollback protocol unchanged.

P: actual native/JIT loop code and full caller are retained. The derived
valid path falls1939→1464 instructions (native714), but code grows202→332B.
No timings or few-nanosecond parity claim. Result clearing still contributes
303 instructions per source call (including delimiter); explicit bitmap word
projection remains large. Those are existing instruction-ABI requirements,
not activation locks/lookups; no private JIT or weakened proof is proposed.
The retained image's historical2048-subprogram cap is explicit. Replaying
this same emitted object on a coherent upstream256-cap image remains open;
143 functions below256 does not establish that replay or all827 coverage.

For accounting, retain the original selected CPU pointer through the update.
A new GS-relative update could select another CPU after migration unless the
actual source/context proves otherwise. This readback adds no such assumption.

Whole path from the shared CALL is retained in call-path.csv:715 native,
1942 before,1467 grouped. The compiled counts include native ENDBR + patched
JMP before the JIT; body-only counts exclude them. No argument adapter is
inserted and caller argument setup is unchanged. These are code counts only.
