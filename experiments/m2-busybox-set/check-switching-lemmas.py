#!/usr/bin/env python3
"""Symbolic protocol preservation tests; no runtime or compiler code generation."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--z3-python', type=Path,
                        default=ROOT/'.build/m2-migration-proof/python')
    args = parser.parse_args()
    sys.path.insert(0, str(args.z3_python.resolve()))
    import z3 as z
    raw = args.out.resolve(); raw.mkdir(parents=True, exist_ok=True)
    rows = []

    def check(name, premises, conclusion, counterexample=False):
        solver = z.Solver()
        solver.add(*premises, z.Not(conclusion))
        (raw/(name+'.smt2')).write_text(solver.to_smt2())
        result = solver.check()
        expected = z.sat if counterexample else z.unsat
        rows.append({'lemma':name, 'expected':str(expected), 'result':str(result)})
        (raw/'queries.json').write_text(json.dumps(rows, indent=2)+'\n')
        if result == z.sat:
            (raw/(name+'.model.txt')).write_text(str(solver.model())+'\n')
        if result != expected:
            raise ValueError(f'{name}: expected {expected}, got {result}')

    integer, boolean = z.IntSort(), z.BoolSort()
    active = z.Array('active', integer, boolean)
    versions = z.Array('frame_versions', integer, integer)
    bindings = z.Array('binding_versions', integer, integer)
    layouts = z.Array('layout_versions', integer, integer)
    views = z.Array('cpu_instruction_versions', integer, integer)
    epoch, new_epoch, task, other, slot, cpu = z.Ints('epoch new_epoch task other slot cpu')
    closed, admitted = z.Bools('closed admitted')
    empty = z.K(integer, z.BoolVal(False))
    uniform = lambda a, v, e, t: z.Implies(z.Select(a,t), z.Select(v,t)==e)
    current = uniform(active,versions,epoch,other)

    entered = z.Store(active, task, True)
    entered_versions = z.Store(versions, task, epoch)
    check('entry-preserves-whole-call-version', [z.Not(closed), current],
          uniform(entered,entered_versions,epoch,other))
    check('leave-preserves-other-frame-versions', [current],
          uniform(z.Store(active,task,False),versions,epoch,other))
    check('old-call-can-drain-before-patching', [z.Select(active,task),
          z.Select(versions,task)==epoch, z.Select(bindings,slot)==epoch],
          z.Select(versions,task)==z.Select(bindings,slot))
    check('empty-frames-have-no-old-execution', [active==empty],
          z.Not(z.Select(active,other)))
    check('partial-patching-unobserved-after-drain', [closed,active==empty],
          z.Implies(z.Select(active,other),
                    z.Select(versions,other)==z.Select(z.Store(bindings,slot,new_epoch),slot)))
    check('publication-preserves-empty-frame-invariant', [closed,active==empty],
          uniform(active,versions,new_epoch,other))
    # A complete typed graph and coherent CPU view are input obligations, not
    # derived from a sampled frame or from verifier admission of a leaf.
    check('released-entry-sees-one-complete-epoch', [admitted,
          bindings==z.K(integer,new_epoch),layouts==z.K(integer,new_epoch),
          views==z.K(integer,new_epoch)],
          z.And(z.Select(z.Store(versions,task,new_epoch),task)==z.Select(bindings,slot),
                z.Select(bindings,slot)==z.Select(layouts,slot),
                z.Select(layouts,slot)==z.Select(views,cpu)))
    # Retirement assumes complete reference discovery and drained handover too.
    roots = z.Array('reference_versions',integer,integer)
    check('no-old-reference-after-complete-rebind', [new_epoch!=epoch,
          roots==z.K(integer,new_epoch)],z.Select(roots,slot)!=epoch)
    handover_dependencies = z.Array('handover_dependencies',integer,boolean)
    changed = z.Array('changed_functions',integer,boolean)
    disjoint_at_slot=z.Not(z.And(z.Select(handover_dependencies,slot),z.Select(changed,slot)))
    check('independent-handover-does-not-call-changed-code',[disjoint_at_slot,
          z.Select(handover_dependencies,slot)],z.Not(z.Select(changed,slot)))

    # External arrivals belong to the stable parking queue, never to the undo
    # snapshot. Integers below are ghost occurrence IDs, not runtime counters.
    sequence = z.SeqSort(integer)
    pending = z.Const('pending',sequence)
    arrival = z.Int('arrival')
    index = z.Int('index')
    appended = z.Concat(pending,z.Unit(arrival))
    check('arrival-preserves-pending-prefix', [index>=0,index<z.Length(pending)],
          appended[index]==pending[index])
    check('arrival-recorded-once-at-tail', [],
          z.And(z.Length(appended)==z.Length(pending)+1,
                appended[z.Length(pending)]==arrival))
    # Undo touches the draft bindings/state, not this queue. Taking pending'
    # unchanged is the separation premise; no unknown effect inverse is proved.
    undo_queue = appended
    check('abort-retains-accepted-arrival', [],
          z.And(z.Length(undo_queue)==z.Length(pending)+1,
                undo_queue[z.Length(pending)]==arrival))

    # The operation progress map and output occurrences are specification state.
    key, make_key, _ = z.TupleSort('OutputOccurrence',[integer,integer])
    seen = z.Array('emitted',key,boolean)
    frontier = z.Array('frontier',integer,integer)
    operation, queried_operation, step = z.Ints('operation queried_operation step')
    cursor = z.Select(frontier,operation)
    point = make_key(queried_operation,step)
    old_invariant = z.Implies(z.Select(seen,point),step<z.Select(frontier,queried_operation))
    after_seen = z.Store(seen,make_key(operation,cursor),True)
    after_frontier = z.Store(frontier,operation,cursor+1)
    check('output-step-advances-nonnegative-progress', [cursor>=0],
          z.And(z.Select(after_frontier,operation)>cursor,
                z.Select(after_frontier,operation)>=0))
    check('output-step-preserves-progress-invariant', [old_invariant],
          z.Implies(z.Select(after_seen,point),step<z.Select(after_frontier,queried_operation)))
    check('next-output-occurrence-is-not-duplicate',
          [z.ForAll([step],z.Implies(z.Select(seen,make_key(operation,step)),step<cursor))],
          z.Not(z.Select(seen,make_key(operation,cursor))))
    wait_progress=z.Array('wait_progress',integer,integer)
    saved_progress=z.Store(wait_progress,task,cursor)
    check('wait-restart-preserves-completed-progress', [],
          z.Select(saved_progress,task)==cursor)

    # Counterexamples are for concrete protocol hazards already exposed by the
    # finite models or censuses, never alternative runtime implementations.
    check('control-patch-before-old-caller-drains', [new_epoch!=epoch,
          z.Select(active,task),z.Select(versions,task)==epoch],
          z.Select(versions,task)==z.Select(z.Store(bindings,slot,new_epoch),slot),True)
    second_slot=z.Int('second_slot')
    partial=z.Store(z.K(integer,epoch),slot,new_epoch)
    check('control-release-partial-binding-graph', [new_epoch!=epoch,slot!=second_slot],
          z.Select(partial,second_slot)==new_epoch,True)
    check('control-publish-layout-with-old-reader', [new_epoch!=epoch,
          z.Select(active,task),z.Select(versions,task)==epoch],
          z.Select(versions,task)==new_epoch,True)
    check('control-current-cpu-sample-misses-suspended-task',
          [task!=other,z.Not(z.Select(active,task)),z.Select(active,other)],
          active==empty,True)
    check('control-abort-restores-old-arrival-snapshot', [],
          z.Length(pending)==z.Length(appended),True)
    second_arrival=z.Int('second_arrival')
    correctly_queued=z.Concat(appended,z.Unit(second_arrival))
    overwritten_queue=z.Concat(pending,z.Unit(second_arrival))
    check('control-concurrent-arrivals-overwrite-a-shared-snapshot', [],
          z.Length(overwritten_queue)==z.Length(correctly_queued),True)
    check('control-wait-restart-replays-completed-output', [cursor>0,
          z.Select(seen,make_key(operation,0))],
          z.Not(z.Select(seen,make_key(operation,0))),True)
    check('control-reverse-restores-stale-progress', [],
          z.Select(frontier,operation)==z.Select(after_frontier,operation),True)
    check('control-unsynchronized-cpu-instruction-view', [new_epoch!=epoch,
          bindings==z.K(integer,new_epoch),z.Select(views,cpu)==epoch],
          z.Select(bindings,slot)==z.Select(views,cpu),True)
    check('control-handover-still-depends-on-changed-component',
          [z.Select(handover_dependencies,slot),z.Select(changed,slot)],
          disjoint_at_slot,True)

    summary={'z3_version':z.get_version_string(),
        'unsat_lemmas':sum(r['result']=='unsat' for r in rows),
        'sat_counterexample_controls':sum(r['result']=='sat' for r in rows),
        'new_kvm_runs':0,'source_admission_gain':0,
        'scope':'Conditional abstract transition preservation over unbounded integer identities, arrays and finite sequences. Manual trace induction; not an implementation, compiled runtime proof, Cordis extension, hardware memory proof, liveness theorem or KVM switching result.'}
    (raw/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (raw/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
    print(json.dumps(summary))


if __name__=='__main__':main()
