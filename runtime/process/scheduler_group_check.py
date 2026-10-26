"""Diagnostics for all prepared methods and overlapping scheduler journals."""
import csv
import gzip
import io
import json


def stages(owners):
    active = []
    yield 'original', set(active)
    for owner in dict.fromkeys(owners):
        active.append(owner)
        yield 'selected-'+owner, set(active)
    for owner in reversed(list(dict.fromkeys(owners))):
        active.remove(owner)
        yield 'restored-'+owner, set(active)


def plan(session, roots, owners, binding, observe, targets, *, lifecycle=False):
    session.link('wrong', [binding(roots[0])], backend='native', module='rt_sched_private',
                 shared_object='fair_sched_class', expect_errno=-95)
    fair = [root for root, owner in zip(roots, owners) if owner == 'fair_sched_class']
    bad = fair[-1] if lifecycle else 'task_fork_fair'
    invalid = [binding(root) for root in fair if root != bad]
    invalid.append(binding(bad, targets['get_rr_interval_fair']))
    session.link('abi', invalid, backend='native', module='rt_sched_private',
                 shared_object='fair_sched_class', expect_errno=-91)
    for owner in dict.fromkeys(owners):
        session.link(owner, [binding(root) for root, own in zip(roots, owners) if own == owner],
                     backend='native', module='rt_sched_private', shared_object=owner)
        session.status(owner).select(owner)
        observe('selected-'+owner)
        session.execute(['/priority-workload', 'pinned'])
        if owner == owners[0]:
            session.link('overlap', [binding(roots[0])], backend='native', module='rt_sched_private',
                         shared_object=owner)
            session.select('overlap');session.commands[-1]['expect_errno']=-22
            session.status('overlap')
    for owner in reversed(list(dict.fromkeys(owners))):
        session.unlink(owner)
        observe('restored-'+owner)
        session.status(owner)
    session.unlink('overlap').status('overlap')


def report(raw):
    def read(path): return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()
    def table(path): return list(csv.DictReader(io.StringIO(read(path))))
    metadata = json.loads(read(raw/'group.json')); roots, owners = metadata['roots'], metadata['owners']
    lifecycle = metadata.get('lifecycle', False)
    output = raw/'session/object-link'; native = raw/'native/native'
    reference = table(native/'affinity.csv')
    if read(native/'affinity.rc').strip() != '0' or len(reference) != 12:
        raise ValueError('native task lifecycle failed')
    observations = []; traces = []; method_counts = []; hotplug = []
    required = {'select_task_rq_dl', 'select_task_rq_rt', 'set_cpus_allowed_fair', 'task_fork_fair'}
    if lifecycle:
        required = {'put_prev_task_idle', 'put_prev_task_stop', 'rq_offline_fair', 'rq_online_fair', 'task_dead_fair', 'yield_task_dl', 'yield_task_rt'}
        expected_hotplug = [dict(cpu='3', before='1', offline='0', restored='1')]
        if table(native/'hotplug.csv') != expected_hotplug: raise ValueError('native CPU hotplug failed')
    for actor, active in stages(owners):
        rows = table(output/(actor+'.csv'))
        if rows != reference: raise ValueError('native lifecycle differs: '+actor)
        if any(row[key] != value for row in rows for key, value in
               dict(children='16', wakeups='64', affinity_checks='80', policy_checks='64', checksums='64').items()):
            raise ValueError('incomplete task lifecycle')
        observations += [dict(actor=actor, **row) for row in rows]
        if lifecycle:
            if any(row['yields'] != '16' for row in rows): raise ValueError('incomplete child yields')
            changes = table(output/(actor+'-hotplug.csv'))
            if changes != expected_hotplug: raise ValueError('CPU hotplug differs: '+actor)
            hotplug += [dict(actor=actor, **row) for row in changes]
        hits = table(output/(actor+'-trace.csv'))
        if [(int(r['method']), int(r['cpu'])) for r in hits] != [(i, cpu) for i in range(len(roots)) for cpu in range(4)]:
            raise ValueError('incomplete generation trace')
        for index, (root, owner) in enumerate(zip(roots, owners)):
            values = [r for r in hits if int(r['method']) == index]
            calls = sum(int(r['calls']) for r in values)
            if any(not int(r['address']) or int(r['calls']) < 0 for r in values):
                raise ValueError('invalid method observation')
            if owner not in active and calls: raise ValueError('restored class still entered: '+root)
            if owner in active and root in required and not calls: raise ValueError('required method not entered: '+root)
            method_counts.append(dict(actor=actor, function=root, owner=owner, selected=owner in active, calls=calls))
        traces += [dict(actor=actor, function=roots[int(row['method'])], **row) for row in hits]
        identity = table(output/(actor+'-identity.csv'))
        if len(identity) != 12 or any(row[key] != value for row in identity for key, value in
                                    dict(order='1', tables_unchanged='1', original_rq='1', errors='0').items()):
            raise ValueError('class identity/order or original runqueue differs')
        target = next(r['address'] for r in hits if int(r['method']) == roots.index('update_curr_fair')) if 'fair_sched_class' in active else '0'
        if any(int(row['target']) != int(target) for row in identity):
            raise ValueError('fair entry did not follow its journal')
    for root in roots:
        if len({r['address'] for r in traces if r['function'] == root}) != 1:
            raise ValueError('method probe moved')
    events = [json.loads(line) for line in read(output/'object-session.jsonl').splitlines()]
    refused = [e for e in events if e['errno']]
    if [(e.get('name'), e['errno']) for e in refused] != [('wrong', -95), ('abi', -91), ('overlap', -22)] or any(e.get('kernel_publications', 0) for e in refused):
        raise ValueError('owner/prototype batch refusal differs')
    prepared = [e for e in events if e['op'] == 'prepare_global' and not e['errno'] and e['name'] != 'overlap']
    expected = [(owner, owners.count(owner), 1) for owner in dict.fromkeys(owners)]
    if [(e['name'], e['compared_versions'], e['kernel_publications']) for e in prepared] != expected:
        raise ValueError('incomplete class journal preparation')
    overlap = [e for e in events if e['op'] == 'status' and e['name'] == 'overlap']
    if [e['controller_journal_open'] for e in overlap] != [True, False, False] or any(e['binding_active'] for e in overlap) or [e['code_units_alive'] for e in overlap] != [1, 1, 0]:
        raise ValueError('overlapping journal became active or retained code')
    statuses = [e for e in events if e['op'] == 'status' and e['name'] != 'overlap']; count = len(set(owners))
    if [e['code_units_alive'] for e in statuses] != [1]*(2*count)+[0]*count:
        raise ValueError('shared code lifetime differs')
    if [e['controller_journal_open'] for e in statuses] != [True]*count+[False]*(2*count):
        raise ValueError('class journals did not retire independently')
    extract = raw/'extract'; extract.mkdir(exist_ok=True)
    for name, rows in [('tasks', observations), ('traces', traces), ('native', reference), ('methods', method_counts),
                       ('sessions', [dict(step=e['step'], op=e['op'], errno=e['errno'], name=e.get('name', ''), code_units_alive=e.get('code_units_alive', ''), journal_open=e.get('controller_journal_open', '')) for e in events])]:
        with (extract/(name+'.csv')).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
    if lifecycle:
        with (extract/'hotplug.csv').open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=hotplug[0], lineterminator='\n'); writer.writeheader(); writer.writerows(hotplug)
    observed = {r['function'] for r in method_counts if r['calls']}
    result = dict(operations=len(events), installed_methods=len(roots), class_journals=count, observations=len(observations),
                children=sum(int(r['children']) for r in observations), pipe_exchanges=sum(int(r['wakeups']) for r in observations),
                observed_native_bodies=len(observed), replacement_probe_hits=sum(r['calls'] for r in method_counts),
                native_children=sum(int(r['children']) for r in reference), cpus=4)
    if lifecycle: result.update(yields=sum(int(row['yields']) for row in observations), hotplug_cycles=len(hotplug), observation_scope=metadata['observation_scope'])
    return result
