# A bad earlier robust node suppressed later cleanup

## Evidence

The [native KVM prototype](../../experiments/proto/robust-futex-broken-chain/README.md)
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

## Cause and choices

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

Retaining owner access preserved the native controls. Bypassing the broken
node demonstrates the traversal dependency, but dropping its still-held lock
loses required cleanup. A real migration would need to preserve that lock's
ownership and cleanup obligation before removing its registration; replacing
only a head pointer does not establish that. Readability alone cannot replace
the write access that owner-death cleanup needs. These are constraints and
options, not a product implementation or a Linux defect.

## Rule location and limits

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
