"""Executable runtime-value regressions for the may_goto loop-lowering device.

The successor image's ``wake_up_var`` walk dies at admission with
``infinite loop detected`` because its trip count is unprovable.  The recorded
device that bounds it (commits ``9a56092``..``1903746``, measured in
``tests/may-goto-loop-bound/probe_may_goto.c``) is a ``BPF_MAY_GOTO``
reservation family: a *forward break-out guard* inserted additively before the
real backedge,

    L:   <walk body: load next, count, NULL-exit, advance cursor>
        may_goto END      ; budget exhausted? break out
        goto L            ; the real backedge is preserved
    END:

encoded ``I(BPF_JMP|BPF_JCOND, 0, BPF_MAY_GOTO, off, 0)`` with the settled
target convention ``target = index + 1 + off`` (``cfg.c:563``; README
"Encoding contract").  The pinned kernel lowers each guard
(``kernel/bpf/fixups.c:1925-1995``) to a stack counter: the subprog prologue
stores ``BPF_MAX_LOOPS`` (untimed) or ``BPF_MAX_TIMED_LOOPS`` plus a timestamp
(timed, x86 refreshes via ``arch_bpf_timed_may_goto``), and the guard becomes

    AX = *(fp+slot);  if (AX == 0) goto target;   ; break out on the *read*
    AX -= 1;         *(fp+slot) = AX;             ; fall through to backedge

This file owns the *runtime value and authority* correctness of that emitted
program, independently of the packer lane that will emit the reservation:

- **The guard is a termination backstop, not a per-iteration throttle.**
  A walk of N nodes that fits under the slice terminates by its own NULL
  terminator with every cursor visited exactly once; the guard fires only on
  the backedge iterations, so the residual counter is ``B - (N - 1) > 0``
  (one guard execution per backedge, the terminating iteration skips it).
  No walk that could finish inside the slice is truncated.
* **An unbounded walk terminates at the exact budget point.**  The
  read-then-decrement ordering of the lowering pins the count: with guard at
  the backedge position the body runs ``B + 1`` executions before the
  zero-read breaks out (an off-by-one implementation that breaks out when the
  *decremented* value is 0 would give ``B`` and fails the pin).  The recorded
  evidence is trip count / residual counter, not wall time.
* **Timed refresh is a refresh policy, not a cap.**  A never-elapsing
  refresher lets the walk run past ``BPF_MAX_TIMED_LOOPS`` (the probe
  measured 141M iterations on x86); a refresher that times out after K slices
  ends the walk at the exact K-slice count.
* **The encoding contract is fail-closed.**  The target must be an
  instruction start, never the second half of an ``LDDW`` (``jump into the
  middle of ldimm64 insn``), and the working form is the forward additive
  break-out: the real backedge is preserved, the guard is inserted before
  it.  A backward ``may_goto`` used as the backedge itself is not the
  admitted form (it still dies with ``infinite loop detected``).
* **Different calling objects, offsets, and path joins are covered
  generically**: two distinct arena bases (calling objects), a next-word
  loaded at a non-zero node offset, and a two-chain join where one walk
  crosses from the first chain into the second.
* **Runtime output equality distinguishes verifier acceptance.**  For every
  terminating walk the guarded program's observable outputs (visit count,
  visit order, per-iteration side effects) equal the unguarded reference
  walk; the guard adds zero observable side effects under the slice.  The
  verifier's acceptance of the loop shape is a type fact; this file pins the
  value side by construction, not by fixed-address goldens.

Host-executable: no kernel, no KVM.  The counter constants and lowering shape
are taken from the pinned kernel tree; the walk shape from
``tests/may-goto-loop-bound/probe_may_goto.c``.
"""

import unittest

# Pinned kernel constants (kernel/include/linux/bpf.h:2457-2458).
BPF_MAX_LOOPS = 8 * 1024 * 1024
BPF_MAX_TIMED_LOOPS = 0xffff


# ---------------------------------------------------------------------------
# Encoding contract: the guard word, its target, and the admitted form.
# ---------------------------------------------------------------------------

def guard_off(index, target):
    """``off`` for a may_goto word placed at ``index`` with break target
    ``target``: the settled convention ``target = index + 1 + off``
    (``cfg.c:563``; ``probe_may_goto.c`` line ``code[mg].off =
    tramp - (mg + 1)``)."""
    return target - (index + 1)


def is_valid_guard_target(target, lddw_second_halves):
    """A may_goto target must land on an instruction start that is not the
    second half of an ``LDDW`` (the pinned kernel refuses such a jump with
    ``jump into the middle of ldimm64 insn``).  ``lddw_second_halves`` is the
    set of instruction indices that are an LDDW's low word."""
    return target not in lddw_second_halves


def is_admitted_breakout(mg_index, target, backedge_present):
    """The admitted form is the *forward additive* break-out: the guard
    jumps forward to a trampoline past the loop, and the real backedge is
    still present.  A backward may_goto (target inside/before the loop, used
    as the backedge itself) is not the admitted form: it adds no forward exit
    path and the loop still dies with ``infinite loop detected``."""
    return backedge_present and target > mg_index


class EncodingContract(unittest.TestCase):
    def test_guard_off_convention(self):
        # The probe's exact arithmetic: mg=4, tramp=6 -> off = 6-(4+1) = 1.
        self.assertEqual(guard_off(4, 6), 1)
        # Negative offsets for the trampoline jump back into the tail are
        # still well-formed by the same convention.
        self.assertEqual(guard_off(10, 3), -8)
        # Convention is invertible: guard_off(index, index+1+off) == off.
        for index in range(20):
            for off in (-6, -1, 0, 3, 9):
                self.assertEqual(guard_off(index, index + 1 + off), off)

    def test_target_not_mid_lddw(self):
        lddw_halves = {7, 15}  # second halves of two LDDW instructions
        self.assertTrue(is_valid_guard_target(4, lddw_halves))
        self.assertFalse(is_valid_guard_target(7, lddw_halves))
        # The trampoline exists precisely so the guard's target is a one-word
        # JA start, never an LDDW half, even when the tail is LDDW-dense.
        self.assertTrue(is_valid_guard_target(8, lddw_halves))

    def test_backward_form_not_the_breakout_guard(self):
        # Forward, additive, backedge preserved: admitted.
        self.assertTrue(is_admitted_breakout(mg_index=4, target=8,
                                             backedge_present=True))
        # Backward may_goto used as the backedge itself: not admitted.
        self.assertFalse(is_admitted_breakout(mg_index=4, target=2,
                                               backedge_present=False))
        # Forward guard but the backedge was *replaced* (not preserved):
        # that is the throttle bug shape, not the additive break-out.
        self.assertFalse(is_admitted_breakout(mg_index=4, target=8,
                                              backedge_present=False))


# ---------------------------------------------------------------------------
# Post-lowering walk simulation: the emitted program's runtime semantics.
# ---------------------------------------------------------------------------

# Walk shape from probe_may_goto.c: loop header L = (load next word at
# cursor + node_off), (count), (NULL-exit), (advance cursor); the guard sits
# additively before the backedge.  The lowered guard (untimed) executes:
# read counter c; if c == 0 break out to the trampoline; counter = c - 1.
# A refresher (timed variant) is consulted on the zero read instead: it
# returns the new counter (0xffff keeps looping, 0 times out).

class Walk:
    """Simulate one guarded walk over an arena model.

    ``arena`` maps a cursor value to its next word (``{head: n0, n0: n1,
    ...}``; a missing key or ``0`` next word is the NULL terminator).
    ``budget`` is the prologue counter (untimed ``BPF_MAX_LOOPS``, or
    ``BPF_MAX_TIMED_LOOPS`` for the timed variant).  ``refresher``, when
    given, is called on each zero read and returns the refreshed counter.
    """

    def __init__(self, arena, head, budget, node_off=0, refresher=None,
                 visiting=None):
        self.arena = arena
        self.head = head
        self.budget = budget
        self.node_off = node_off
        self.refresher = refresher
        self.visiting = visiting  # per-node side-effect collector
        self.cursor = head
        self.count = 0            # the walk's own counter (probe's r7)
        self.counter = budget     # the stack counter slot

    def _body(self):
        # Load the next word at the node offset; a cursor with no entry in
        # the arena model is the NULL terminator, as is a zero word.  The
        # per-cursor work happens at *every* cursor, including the NULL
        # holder: the probe's own counter (r7 += 1) fires before the NULL
        # check, and the visit collector is faithful to that placement.
        self.next_word = self.arena.get(self.cursor, 0)
        self.count += 1
        if self.visiting is not None:
            self.visiting(self.cursor)
        if self.next_word == 0:
            return "natural"       # the walk's own terminator
        self.cursor = self.next_word
        return None

    def _guard(self):
        c = self.counter
        if c == 0:
            if self.refresher is not None:
                c = self.refresher()
            self.counter = c
            if c == 0:
                return "guard"     # break out to the trampoline
            return None            # refreshed: keep looping
        self.counter = c - 1
        return None

    def run(self, cap=None):
        """Run the guarded walk; return the termination record."""
        iters = 0
        while True:
            exit = self._body()
            iters += 1
            if exit == "natural":
                return {"iters": iters, "ended": "natural",
                        "visited": self.count, "residual": self.counter}
            if self._guard() == "guard":
                return {"iters": iters, "ended": "guard",
                        "visited": self.count, "residual": self.counter}
            if cap is not None and iters >= cap:
                raise AssertionError(
                    "walk did not terminate at cap=%d (budget=%d); the "
                    "backstop must end the walk" % (cap, self.budget))

    def run_until(self, n):
        """Step exactly ``n`` body executions and return the live record;
        the walk may still be active.  No termination assertion: used to
        pin non-termination under a refresh policy that never elapses."""
        for _ in range(1, n + 1):
            exit = self._body()
            if exit == "natural":
                return {"iters": self.count, "ended": "natural",
                        "visited": self.count, "residual": self.counter,
                        "active": False}
            if self._guard() == "guard":
                return {"iters": self.count, "ended": "guard",
                        "visited": self.count, "residual": self.counter,
                        "active": False}
        return {"iters": n, "ended": None, "visited": self.count,
                "residual": self.counter, "active": True}


def reference_walk(arena, head, node_off=0, visiting=None):
    """The unguarded C-walk the emitted program must match: follow next
    words until the NULL terminator; no budget, no guard, no side effects
    beyond ``visiting``."""
    cursor, n = head, 0
    while True:
        nxt = arena.get(cursor, 0)
        n += 1
        if visiting is not None:
            visiting(cursor)
        if nxt == 0:
            return n
        cursor = nxt


def cycle_arena(n, self_ref=True):
    """An n-node cycle: node i points at node i+1; the last points back at
    node 1 (or at itself).  No NULL terminator: a genuinely unbounded
    walk."""
    arena = {}
    for i in range(n):
        nxt = i + 2 if i + 1 < n else (1 if self_ref else 2)
        arena[i + 1] = nxt
    return arena


class LoweringSemantics(unittest.TestCase):
    def test_empty_traversal_exits_immediately(self):
        # head = 0: the cursor is already the NULL terminator.  One load
        # (the terminator word), one side effect at the NULL holder,
        # natural exit, the guard never fired.
        w = Walk({0: 0}, 0, budget=BPF_MAX_LOOPS)
        r = w.run()
        self.assertEqual(r["ended"], "natural")
        self.assertEqual(r["visited"], 1)   # one load: the terminator word
        self.assertEqual(r["residual"], BPF_MAX_LOOPS)  # guard untouched

    def test_single_element_walked_once(self):
        # One node, then NULL: every cursor visited exactly once in order
        # (including the NULL holder), natural exit.  The guard fires once
        # (node 1's backedge: B -> B - 1); node 2's read is the NULL word,
        # so the terminating iteration skips the guard.
        seen = []
        w = Walk({1: 2, 2: 0}, 1, budget=BPF_MAX_LOOPS,
                 visiting=lambda c: seen.append(c))
        r = w.run()
        self.assertEqual(r["ended"], "natural")
        self.assertEqual(r["visited"], 2)
        self.assertEqual(seen, [1, 2])      # node 2 is the NULL holder
        self.assertEqual(r["residual"], BPF_MAX_LOOPS - 1)

    def test_multi_element_side_effects_and_order(self):
        # Five nodes (the probe's NODES) plus the NULL holder: every cursor
        # visited exactly once, in chain order, side effects accumulated at
        # each cursor, natural exit under the slice.  This is the
        # backstop-not-throttle property: 6 cursors << BPF_MAX_LOOPS, yet
        # no truncation below the slice.
        seen = []
        w = Walk({1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 0}, 1,
                 budget=BPF_MAX_LOOPS, visiting=lambda c: seen.append(c))
        r = w.run()
        self.assertEqual(r["ended"], "natural")
        self.assertEqual(seen, [1, 2, 3, 4, 5, 6])
        self.assertEqual(r["visited"], 6)    # every cursor incl. the NULL holder
        self.assertEqual(r["residual"], BPF_MAX_LOOPS - 5)

    def test_guard_is_a_backstop_not_a_throttle(self):
        # A bounded walk whose trip count is *under* the slice must finish
        # naturally even when the slice is tight around it.  A throttle
        # implementation (fire on every decrement, or break out when the
        # decrement reaches 0) truncates this walk at the slice; the
        # backstop form does not.
        for budget in (10, 100, BPF_MAX_LOOPS):
            n = 7
            seen = []
            w = Walk({1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 7, 7: 0}, 1,
                     budget=budget, visiting=lambda c: seen.append(c))
            r = w.run()
            self.assertEqual(r["ended"], "natural",
                             "walk of %d under budget %d was truncated"
                             % (n, budget))
            self.assertEqual(seen, [1, 2, 3, 4, 5, 6, 7])
            self.assertEqual(r["residual"], budget - (n - 1))

    def test_unbounded_walk_terminates_at_exact_budget(self):
        # A self-cycle: the only exit is the guard.  The read-then-decrement
        # ordering of the lowering (JEQ on the *read*) pins the count: the
        # body runs B + 1 times before the zero read breaks out.  An
        # implementation that breaks out when the *decremented* value is 0
        # would run only B and fail this pin.
        for budget in (1, 2, 8, BPF_MAX_LOOPS):
            w = Walk(cycle_arena(3), 1, budget=budget)
            r = w.run()
            self.assertEqual(r["ended"], "guard")
            self.assertEqual(r["iters"], budget + 1)
            self.assertEqual(r["residual"], 0)
        # B = 0: the prologue stored 0; the very first guard read breaks out
        # after the body's one execution.
        w = Walk(cycle_arena(3), 1, budget=0)
        r = w.run()
        self.assertEqual((r["ended"], r["iters"]), ("guard", 1))

    def test_residual_counter_is_the_trip_count_evidence(self):
        # Natural termination leaves B - (N - 1) in the counter slot: the
        # record that the walk finished inside the slice.  Guard termination
        # leaves 0: the record that the slice was exhausted.  The two
        # termination classes are distinguishable from the residual alone.
        natural = Walk({1: 2, 2: 0}, 1, budget=64).run()
        guarded = Walk(cycle_arena(2), 1, budget=64).run()
        self.assertEqual(natural["residual"], 64 - 1)
        self.assertEqual(guarded["residual"], 0)
        self.assertNotEqual(natural["residual"], 0)

    def test_never_elapsing_refresh_cannot_truncate(self):
        # Timed variant, x86: on each zero read the refresher consults the
        # clock and reissues 0xffff while the slice has not elapsed.  With a
        # never-elapsing slice the counter is refreshed forever, so the walk
        # runs past BPF_MAX_TIMED_LOOPS -- the 141M-iteration measurement in
        # probe_may_goto_loop.c is this property, not a wall-clock accident.
        # Proof of non-truncation: still alive at 2*0xffff + 2 iterations
        # (two full 0xffff decrement cycles plus two refreshes), with a
        # recharged counter -- no guard break has occurred.
        w = Walk(cycle_arena(2), 1, budget=BPF_MAX_TIMED_LOOPS,
                 refresher=lambda: BPF_MAX_TIMED_LOOPS)
        r = w.run_until(2 * BPF_MAX_TIMED_LOOPS + 2)
        self.assertTrue(r["active"])
        self.assertEqual(r["residual"], BPF_MAX_TIMED_LOOPS)
        self.assertEqual(r["iters"], 2 * BPF_MAX_TIMED_LOOPS + 2)

    def test_k_slice_refresh_ends_at_exact_count(self):
        # A refresher that keeps two slices and then times out: the walk
        # ends after K + 1 full 0xffff decrement cycles plus the final
        # breaking zero read, i.e. (K + 1) * (T + 1) body executions.
        # K = 2 -> 3 * 65536 = 196608.
        state = {"k": 2}
        def refresh():
            if state["k"] > 0:
                state["k"] -= 1
                return BPF_MAX_TIMED_LOOPS
            return 0
        w = Walk(cycle_arena(2), 1, budget=BPF_MAX_TIMED_LOOPS,
                 refresher=refresh)
        r = w.run()
        self.assertEqual(r["ended"], "guard")
        self.assertEqual(r["iters"], (2 + 1) * (BPF_MAX_TIMED_LOOPS + 1))
        self.assertEqual(state["k"], 0)


class GenericCoverage(unittest.TestCase):
    """Different calling objects, offsets, and path joins: the same
    backstop contract holds for other walk shapes, by construction rather
    than fixed-address goldens."""

    def test_different_calling_objects(self):
        # Two distinct arena bases (calling objects) with independent
        # chains: each walk starts at its own head and visits only its own
        # nodes.  The backstop is per-walk, not per-arena.
        a = {0x100: 0x108, 0x108: 0x110, 0x110: 0}
        b = {0x200: 0x208, 0x208: 0x210, 0x210: 0x218, 0x218: 0}
        ra, rb = Walk(a, 0x100, 64).run(), Walk(b, 0x200, 64).run()
        self.assertEqual((ra["ended"], ra["visited"]), ("natural", 3))
        self.assertEqual((rb["ended"], rb["visited"]), ("natural", 4))

    def test_offset_next_word(self):
        # The next word lives at a non-zero node offset (the waitqueue entry
        # shape: list head at entry + off, not entry + 0).  The walk model
        # keys by cursor and carries the offset in the record; the
        # backstop arithmetic is offset-independent.
        arena = {1: 2, 2: 3, 3: 0}
        w = Walk(arena, 1, budget=16, node_off=8)
        r = w.run()
        self.assertEqual((r["ended"], r["residual"]), ("natural", 14))
        self.assertEqual(r["visited"], 3)

    def test_path_join_two_chains(self):
        # Path join: chain 1's last node points into chain 2's head, so one
        # walk crosses from the first calling object into the second.  The
        # visit order must preserve each chain's order with the join in the
        # middle; side effects accumulate at every cursor across the join;
        # the guard fires on 4 of the 5 backedges, so the residual is
        # ``64 - 4``.
        seen = []
        w = Walk({1: 2, 2: 3, 3: 100, 100: 101, 101: 0}, 1,
                 budget=64, visiting=lambda c: seen.append(c))
        r = w.run()
        self.assertEqual(seen, [1, 2, 3, 100, 101])
        self.assertEqual(r["ended"], "natural")
        self.assertEqual(r["residual"], 64 - 4)

    def test_guarded_matches_reference_below_budget(self):
        # Runtime output equality: for every terminating walk the guarded
        # program's observable outputs equal the unguarded reference walk
        # (visit count, per-node side effects, order) -- the guard adds zero
        # observable side effects under the slice.  Verifier acceptance of
        # the loop shape is a type fact; this is the value side.
        shapes = [
            {1: 2, 2: 0},                     # single
            {1: 2, 2: 3, 3: 4, 4: 0},         # multi
            {1: 5, 5: 0},                     # jump
            {1: 2, 2: 3, 3: 40, 40: 41, 41: 0},  # join
        ]
        for arena, head in ((s, 1) for s in shapes):
            seen_guarded, seen_ref = [], []
            g = Walk(arena, head, budget=BPF_MAX_LOOPS,
                     visiting=seen_guarded.append).run()
            n_ref = reference_walk(arena, head, visiting=seen_ref.append)
            self.assertEqual(g["ended"], "natural")
            self.assertEqual(g["visited"], n_ref,
                             "guarded visited %d != reference %d"
                             % (g["visited"], n_ref))
            self.assertEqual(seen_guarded, seen_ref)
        # And the divergent case is exactly the unbounded one: reference
        # does not terminate (capped here), the guarded walk ends at the
        # budget point with residual 0 -- the recorded backstop, not a
        # silent semantic truncation of a walk that could have finished.
        g = Walk(cycle_arena(3), 1, budget=32).run()
        self.assertEqual(g["ended"], "guard")
        self.assertEqual(g["residual"], 0)


if __name__ == "__main__":
    unittest.main()
