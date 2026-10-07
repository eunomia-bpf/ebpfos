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
    cpu_visibility = z.Array('cpu_instruction_versions', integer, integer)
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
          cpu_visibility==z.K(integer,new_epoch)],
          z.And(z.Select(z.Store(versions,task,new_epoch),task)==z.Select(bindings,slot),
                z.Select(bindings,slot)==z.Select(layouts,slot),
                z.Select(layouts,slot)==z.Select(cpu_visibility,cpu)))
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
          bindings==z.K(integer,new_epoch),z.Select(cpu_visibility,cpu)==epoch],
          z.Select(bindings,slot)==z.Select(cpu_visibility,cpu),True)
    check('control-handover-still-depends-on-changed-component',
          [z.Select(handover_dependencies,slot),z.Select(changed,slot)],
          disjoint_at_slot,True)

    # Kernel views are distinct from instruction visibility on CPUs. All
    # arrays below describe source bindings; they add no per-call runtime check.
    task_views = z.Array('task_kernel_views', integer, integer)
    table_sort = z.ArraySort(integer, integer)
    view_entries = z.Array('view_entry_tables', integer, table_sort)
    object_code = z.Array('object_operation_versions', integer, integer)
    object_domains = z.Array('object_ownership_domains', integer, integer)
    domain_layouts = z.Array('domain_layout_versions', integer, table_sort)
    callback_code = z.Array('registered_callback_versions', integer, integer)
    frame_domains = z.Array('frame_ownership_domains', integer, integer)
    object_id, domain, callback, view_a, view_b = z.Ints('object domain callback view_a view_b')
    task_entry = z.Select(z.Select(view_entries,z.Select(task_views,task)),slot)
    changed_task_views = z.Store(task_views,task,view_b)
    check('view-task-entry-binds-current-task-table', [],
          z.Select(z.Store(versions,task,task_entry),task)==task_entry)
    check('view-task-change-preserves-other-task', [task!=other],
          z.Select(changed_task_views,other)==z.Select(task_views,other))
    # Object entry selection does not consult the receiving task's view.
    entered_object = z.Store(versions,task,z.Select(object_code,object_id))
    check('view-passed-object-enters-own-implementation', [],
          z.Select(entered_object,task)==z.Select(object_code,object_id))
    original_object_epoch=z.Select(object_code,object_id)
    retained_objects=object_code
    check('view-task-change-retains-existing-object-binding', [],
          z.Select(retained_objects,object_id)==original_object_epoch)
    registered=z.Store(callback_code,callback,z.Select(versions,task))
    check('view-callback-captures-registering-frame-version', [],
          z.Select(registered,callback)==z.Select(versions,task))
    check('view-taskless-callback-retains-registered-version',
          [z.Select(registered,callback)==epoch],
          z.Select(registered,callback)==epoch)
    selected_domain=z.Select(object_domains,object_id)
    object_layout=z.Select(z.Select(domain_layouts,selected_domain),slot)
    check('view-object-layout-follows-object-domain',
          [z.Select(frame_domains,task)==selected_domain],
          z.Select(z.Select(domain_layouts,z.Select(frame_domains,task)),slot)==object_layout)
    complete_domain_drain=z.ForAll([other],z.Implies(z.Select(active,other),
                                    z.Select(frame_domains,other)!=domain))
    check('view-domain-drain-excludes-other-view-object-frame',
          [complete_domain_drain,z.Select(frame_domains,other)==domain],
          z.Not(z.Select(active,other)))
    next_domain_layouts=z.Store(domain_layouts,domain,z.K(integer,new_epoch))
    check('view-private-migration-preserves-other-domain',
          [selected_domain!=domain],
          z.Select(z.Select(next_domain_layouts,selected_domain),slot)==object_layout)
    # Retirement quantifies over live object/callback holders as well as tasks.
    live_objects=z.Array('live_object_holders',integer,boolean)
    live_callbacks=z.Array('live_callback_holders',integer,boolean)
    no_object_holder=z.ForAll([object_id],z.Implies(z.Select(live_objects,object_id),
                                  z.Select(object_code,object_id)!=epoch))
    no_callback_holder=z.ForAll([callback],z.Implies(z.Select(live_callbacks,callback),
                                  z.Select(callback_code,callback)!=epoch))
    check('view-retirement-excludes-live-object-holder',[no_object_holder,
          z.Select(live_objects,object_id)],z.Select(object_code,object_id)!=epoch)
    check('view-retirement-excludes-live-registered-callback',[no_callback_holder,
          z.Select(live_callbacks,callback)],z.Select(callback_code,callback)!=epoch)
    # This assumes the difficult joint-step premise. It does not infer that
    # independently verified variants actually satisfy it on shared Linux state.
    shared_state=z.Int('shared_state')
    invariant=z.Function('shared_invariant',integer,boolean)
    step_a=z.Function('variant_a_shared_step',integer,integer)
    step_b=z.Function('variant_b_shared_step',integer,integer)
    state=z.Int('arbitrary_shared_state')
    jointly_preserve=z.And(
        z.ForAll([state],z.Implies(invariant(state),invariant(step_a(state)))),
        z.ForAll([state],z.Implies(invariant(state),invariant(step_b(state)))))
    check('view-level3-composition-under-joint-invariant-premise',
          [invariant(shared_state),jointly_preserve],
          z.And(invariant(step_a(step_b(shared_state))),invariant(step_b(step_a(shared_state)))))

    check('control-view-change-with-old-task-frame',[view_a!=view_b,
          z.Select(active,task),z.Select(task_views,task)==view_a,
          z.Select(versions,task)==view_a],
          z.Select(versions,task)==z.Select(changed_task_views,task),True)
    check('control-view-object-retagged-by-receiving-task',[epoch!=new_epoch,
          z.Select(object_code,object_id)==epoch,task_entry==new_epoch],
          task_entry==z.Select(object_code,object_id),True)
    check('control-view-callback-uses-taskless-default',[epoch!=new_epoch,
          z.Select(callback_code,callback)==epoch],
          z.Select(callback_code,callback)==new_epoch,True)
    check('control-view-task-only-drain-misses-passed-object-user',
          [task!=other,z.Not(z.Select(active,task)),z.Select(active,other),
           z.Select(frame_domains,other)==domain],complete_domain_drain,True)
    check('control-view-task-retirement-misses-live-object',
          [z.Not(z.Select(active,task)),z.Select(live_objects,object_id),
           z.Select(object_code,object_id)==epoch],no_object_holder,True)
    check('control-view-task-retirement-misses-callback',
          [z.Not(z.Select(active,task)),z.Select(live_callbacks,callback),
           z.Select(callback_code,callback)==epoch],no_callback_holder,True)
    # One shared direct call site cannot acquire different per-view targets.
    check('control-view-patching-shared-instance-tears-other-view',
          [epoch!=new_epoch,z.Select(active,other),z.Select(versions,other)==epoch],
          z.Select(z.Store(bindings,slot,new_epoch),slot)==z.Select(versions,other),True)
    # Two unlocked read/modify/write sequences can both be right in isolation
    # and lose one completed increment when interleaved. This is a diagnostic
    # counterexample to missing joint synchronization/refinement, not Linux code.
    counter,read_a,read_b,completed=z.Ints('counter read_a read_b completed')
    check('control-view-independent-serial-increments-lose-shared-operation',
          [counter==0,read_a==counter,read_b==counter,completed==2],
          read_b+1==counter+completed,True)

    # A dispatch set is part of the published dependency graph. These are
    # ghost sets over function identities, not a product pointer-ID scheme.
    target, new_target, cell = z.Ints('target new_target cell')
    target_set = z.Array('published_field_targets',integer,boolean)
    verified_targets = z.Array('verified_field_targets',integer,boolean)
    pointer_cells = z.Array('live_field_values',integer,integer)
    live_cells = z.Array('live_field_cells',integer,boolean)
    complete_set=z.ForAll([cell],z.Implies(z.Select(live_cells,cell),
                         z.Select(target_set,z.Select(pointer_cells,cell))))
    admitted_set=z.ForAll([target],z.Implies(z.Select(target_set,target),
                                          z.Select(verified_targets,target)))
    extended_set=z.Store(target_set,new_target,True)
    stored_cells=z.Store(pointer_cells,cell,new_target)
    check('dispatch-live-field-target-is-verified',
          [complete_set,admitted_set,z.Select(live_cells,cell)],
          z.Select(verified_targets,z.Select(pointer_cells,cell)))
    check('dispatch-add-verified-target-preserves-admission',
          [admitted_set,z.Select(verified_targets,new_target)],
          z.Implies(z.Select(extended_set,target),z.Select(verified_targets,target)))
    check('dispatch-store-and-set-publication-preserves-live-membership',
          [complete_set,z.Select(live_cells,cell)],
          z.Implies(z.Select(live_cells,other),
                    z.Select(extended_set,z.Select(stored_cells,other))))
    check('dispatch-partial-publication-unobserved-after-complete-drain',
          [closed,active==empty],
          z.Implies(z.Select(active,task),
                    z.Select(target_set,z.Select(stored_cells,cell))))
    check('control-dispatch-store-before-target-set-publication',
          [z.Select(live_cells,cell),z.Not(z.Select(target_set,new_target))],
          z.Select(target_set,z.Select(stored_cells,cell)),True)
    check('control-dispatch-publish-unverified-target',
          [z.Not(z.Select(verified_targets,new_target))],
          z.Implies(z.Select(extended_set,new_target),
                    z.Select(verified_targets,new_target)),True)
    check('control-dispatch-remove-still-live-object-target',
          [complete_set,z.Select(live_cells,cell),
           z.Select(pointer_cells,cell)==target],
          z.Select(z.Store(target_set,target,False),
                   z.Select(pointer_cells,cell)),True)

    # Linux timer expiry detaches the queued object and saves its function
    # pointer before calling it. The queue and executing holder are distinct
    # specification populations; neither is a runtime switch counter.
    queued_callbacks=z.Array('queued_callback_occurrences',integer,boolean)
    running_callbacks=z.Array('executing_callback_holders',integer,boolean)
    saved_callback_versions=z.Array('saved_callback_versions',integer,integer)
    detached_queue=z.Store(queued_callbacks,callback,False)
    executing=z.Store(running_callbacks,callback,True)
    captured_callback=z.Store(saved_callback_versions,callback,
                              z.Select(callback_code,callback))
    check('effect-detach-captures-registering-version-in-executing-holder', [],
          z.And(z.Not(z.Select(detached_queue,callback)),
                z.Select(executing,callback),
                z.Select(captured_callback,callback)==z.Select(callback_code,callback)))
    # Rebinding a still-pending registration changes its code binding, not
    # its accepted occurrence/order. Observers remain closed until publication.
    rebound_callback=z.Store(callback_code,callback,new_epoch)
    callback_pending=z.Const('callback_pending_occurrences',sequence)
    after_rebind_pending=callback_pending
    check('effect-rebind-preserves-pending-occurrences-and-order', [closed],
          z.And(after_rebind_pending==callback_pending,
                z.Select(rebound_callback,callback)==new_epoch))
    check('control-effect-unlinked-queue-still-has-executing-old-callback',
          [epoch!=new_epoch,queued_callbacks==empty,
           z.Select(running_callbacks,callback),
           z.Select(saved_callback_versions,callback)==epoch],
          z.Not(z.And(z.Select(running_callbacks,callback),
                      z.Select(saved_callback_versions,callback)==epoch)),True)
    # timer_delete_sync does not stop another producer from rearming after
    # the synchronized delete returns. The source producer must be drained
    # or its operation parked; shutdown-and-drop is not a switch protocol.
    producer_open=z.Bool('old_callback_producer_open')
    after_rearm=z.Store(queued_callbacks,callback,True)
    check('control-effect-sync-delete-with-open-producer-can-rearm-old-code',
          [producer_open,epoch!=new_epoch,queued_callbacks==empty,
           running_callbacks==empty,z.Select(callback_code,callback)==epoch],
          z.Not(z.And(z.Select(after_rearm,callback),
                      z.Select(callback_code,callback)==epoch)),True)

    summary={'z3_version':z.get_version_string(),
        'unsat_lemmas':sum(r['result']=='unsat' for r in rows),
        'sat_counterexample_controls':sum(r['result']=='sat' for r in rows),
        'new_kvm_runs':0,'source_admission_gain':0,
        'scope':'Conditional abstract transition preservation including kernel-view entry/object/callback bindings, field-dispatch publication and separate queued/executing callback holders over unbounded integer identities, arrays and finite sequences. Complete target/producer/holder discovery, BTF prototype/context agreement, source synchronization and Level-3 joint invariant preservation are assumed obligations, not proven properties of Linux variants. Manual trace induction; not an implementation, compiled runtime proof, Cordis extension, hardware memory proof, liveness theorem or KVM switching result.'}
    (raw/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (raw/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
    print(json.dumps(summary))


if __name__=='__main__':main()
