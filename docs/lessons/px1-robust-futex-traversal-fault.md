# A bad earlier robust node suppressed later cleanup

Retaining a later held lock and its pending pointer does not ensure exit cleanup reaches it. An earlier inaccessible registration can stop the entire Linux traversal; a parent mapping does not supply access in the exiting owner's address space. Retirement must preserve the preceding cleanup path, not just the target object. [Control](../../experiments/proto/archive/process-versions/robust-futex-broken-chain/README.md).

## What happened

On 2026-10-10 commit `94b18572` records the page-protection and bypass controls, compiled with GCC 13.3.0/C++17 and run with QEMU 8.2.2 in four-vCPU KVM.

The [native KVM prototype](../../experiments/proto/archive/process-versions/robust-futex-broken-chain/README.md)
completed 36 cases on Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63;
[compressed raw output and checked analysis](../../results/px1-robust-futex-broken-chain-20261010a/)
retain all records. A child registered an explicit two-node robust list in
three shared pages. One waiter used the later word. After confirming actual
sleep, the child acknowledged changing the first node's page protection.
Proc confirmed owner permissions, writable head/later node, unchanged writable
parent mapping, and the owner blocked again before its exit.

In six no-access/held cases, both words stayed held and the later waiter
remained asleep. Six read-only/held cases had the same outcome although the
list link was readable. Marking the accessible later node pending did not
rescue it in six further no-access cases. Every stranded waiter remained
asleep across at least 5 ms; a manual wake drained it without changing the
word. Raw futex success was not lock acquisition.

Writable controls cleaned up both words. Bypassing the inaccessible first
node restored later cleanup while leaving the first held word unchanged.
Making an initially zero-owner first word read-only also allowed later
cleanup. Every policy had a separate untouched reference in the same initial
state; all 36 references delivered later cleanup. All 72 owners were reaped
and 72 waiter threads joined.

## Root cause

The inspected [exit traversal](../../kernel/kernel/futex/core.c) returns on
an inaccessible link or a failed `handle_futex_death`. The latter reads the
word, checks its owner and, for a held word, needs to write owner-death state.
Failure to obtain writable access ends the traversal even when the next
pointer was readable. A zero-owner linked word needs no update, so read-only
access sufficed in that control. Pending cleanup runs after the list loop;
an early return prevents reaching it. Individual cleanup calls were not
traced; source inspection explains the measured words and wakes without
claiming the existing image matches every current checkout file.

Thus an accessible later object and its valid pending pointer are insufficient
if an earlier registration becomes inaccessible. Keeping storage alive in
another address space is also insufficient. This extends the
[pending-root finding](px1-robust-futex-pending-state.md): the pointer is a
separate root, but its cleanup still depends on successful preceding traversal.

## Options and trade-offs

Retaining owner access preserved the native controls. Bypassing the broken
node demonstrates the traversal dependency, but dropping its still-held lock
loses required cleanup. A real migration would need to preserve that lock's
ownership and cleanup obligation before removing its registration; replacing
only a head pointer does not establish that. Readability alone cannot replace
the write access that owner-death cleanup needs. These are constraints and
options, not a product implementation or a Linux defect.
Retaining writable storage defers reclamation; repairing the full registration
chain costs migration and ownership coordination. Bypassing a held lock is
cheap but loses its Linux cleanup obligation. None of these native controls
supplies a stock-verifier pointer contract or compiled retirement speed.
The design's retirement and effect rules require both accessible storage and
preserved source effects. [Design](../design.md), [prototype](../../experiments/proto/archive/process-versions/robust-futex-broken-chain/README.md).

## Decision and rule location

[Design P4/P5 and Safety](../design.md) own abstract state, effect reversal,
reachable storage and retirement. This adds evidence without changing those
rules or the LS-owned index. The prototype uses constructed native ABI states,
not pthread mutex migration. No BTF generator, PI lock, compiled component,
concurrent owner mutation or actual memory reclamation was tested.

Protection operations and clocks took 9.34–7,856.70 us; natural candidate
returns 0.047–3.448 ms. Command acknowledgement and proc inspection are outside
that operation timing. The selected `kvm-clock` and all scheduling outliers
remain in raw output; neither measurement establishes a retirement pause
bound. All records parsed without serial repair.

## Notice it early

Check accessibility and required writes in the dying owner's address space
for every preceding node. Test readable-but-not-writable held words separately
from zero-owner words, and retain a later pending pointer as a negative
control. Those cases distinguish missing link access, missing update access
and unvisited pending cleanup in `94b18572`.

## Related lessons

[Pending robust roots](px1-robust-futex-pending-state.md), [mixed offsets](px1-robust-futex-mixed-offsets.md), [owner-exit registrations](px1-robust-futex-exit-registration.md), [effect retirement](effect-ledger-retirement.md).
