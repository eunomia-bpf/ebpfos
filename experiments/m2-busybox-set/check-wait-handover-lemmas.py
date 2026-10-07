#!/usr/bin/env python3
"""Conditional wait-handover formulas; test/report code, not a runtime."""
import argparse
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--z3-python', type=Path,
                        default=Path('.build/m2-migration-proof/python'))
    args = parser.parse_args()
    sys.path.insert(0, str(args.z3_python.resolve()))
    import z3 as z
    raw = args.out.resolve()
    raw.mkdir(parents=True, exist_ok=True)
    rows = []

    def check(name, premises, conclusion, counterexample=False):
        solver = z.Solver()
        solver.add(*premises, z.Not(conclusion))
        (raw / (name + '.smt2')).write_text(solver.to_smt2())
        result = solver.check()
        expected = z.sat if counterexample else z.unsat
        rows.append({'query': name, 'expected': str(expected), 'result': str(result)})
        if result == z.sat:
            (raw / (name + '.model.txt')).write_text(str(solver.model()) + '\n')
        if result != expected:
            raise ValueError(f'{name}: expected {expected}, got {result}')

    # Ghost linearization positions, not runtime sequence counters. One waiter,
    # one persistent predicate publication, and its compatible wake notification.
    arm, recheck, publish, wake, sleep = z.Ints('arm recheck publish wake sleep')
    order = [arm < recheck, recheck < sleep, publish < wake,
             z.Distinct(arm, recheck, publish, wake, sleep)]
    false_at_recheck = publish > recheck
    compatible_wake_completed = wake < sleep
    # The supplied source ordering and registration/context assumptions make a
    # compatible wake between arm and sleep leave this task runnable.
    wake_makes_runnable = z.And(arm < wake, wake < sleep)
    check('sleep-after-false-check-cannot-miss-before-arm-publication',
          order + [false_at_recheck], publish > arm)
    check('compatible-wake-before-sleep-prevents-blocking',
          order + [false_at_recheck, compatible_wake_completed], wake_makes_runnable)
    check('notification-before-arm-requires-predicate-success',
          order + [wake < arm], publish < recheck)
    check('control-recheck-before-arm-loses-notification',
          [recheck < publish, publish < wake, wake < arm, arm < sleep],
          wake_makes_runnable, True)
    check('control-wake-before-predicate-publication-loses-notification',
          [wake < arm, arm < recheck, recheck < publish, publish < sleep],
          wake_makes_runnable, True)

    # Boolean runnable obligations for one non-exclusive default wake. These
    # are not arbitrary callback keys, exclusive quotas, timers or input events.
    pending, notification, later = z.Bools('pending notification later')
    after = z.Or(pending, notification)
    check('coalescing-wake-retains-existing-obligation', [pending], after)
    check('coalescing-wake-retains-new-obligation', [notification], after)
    check('repeated-wake-is-idempotent', [], z.Or(after, notification) == after)
    check('coalescing-order-is-independent', [],
          z.Or(z.Or(pending, notification), later) == z.Or(z.Or(pending, later), notification))
    # Snapshot content is migrated while notifications append to a stable,
    # separately synchronized handover location. The final merge must observe
    # every notification in its closed interval; no concurrent overwrite exists.
    checkpoint, arrived_during_prepare = z.Bools('checkpoint arrived_during_prepare')
    current = z.Or(checkpoint, arrived_during_prepare)
    check('handover-retains-wake-after-migration-checkpoint',
          [arrived_during_prepare], current)
    check('control-commit-restores-stale-runnable-snapshot',
          [z.Not(checkpoint), arrived_during_prepare], checkpoint, True)

    # Stable wait-record identity and single linearized ownership are premises.
    # A wake only changes readiness; two resumes may not both claim one record.
    active, first_attempt, second_attempt = z.Bools('active first_attempt second_attempt')
    first_claim = z.And(first_attempt, z.Not(active))
    active_after_first = z.Or(active, first_claim)
    second_claim = z.And(second_attempt, z.Not(active_after_first))
    check('serialized-resume-claims-have-one-owner', [],
          z.Not(z.And(first_claim, second_claim)))
    stale_second_claim = z.And(second_attempt, z.Not(active))
    check('control-concurrent-claims-read-one-snapshot',
          [z.Not(active), first_attempt, second_attempt],
          z.Not(z.And(first_claim, stale_second_claim)), True)

    integer, boolean = z.IntSort(), z.BoolSort()
    task, other = z.Ints('task other')
    ready = z.Array('ready', integer, boolean)
    check('waking-one-record-preserves-other-readiness', [task != other],
          z.Select(z.Store(ready, task, True), other) == z.Select(ready, other))

    summary = {'solver': z.get_full_version(),
               'unsat_queries': sum(r['result'] == 'unsat' for r in rows),
               'sat_missing_premise_controls': sum(r['result'] == 'sat' for r in rows),
               'queries': rows,
               'scope': 'Conditional sequential linearization/Boolean readiness and single ownership; no source lowering, LKMM, fairness, exclusive selection, compiled runtime, admission or KVM proof.'}
    (raw / 'queries.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({k: v for k, v in summary.items() if k != 'queries'}))


if __name__ == '__main__':
    main()
