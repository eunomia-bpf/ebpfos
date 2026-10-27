"""KVM diagnostic for object views and shared class journals in one Session."""
import csv
import gzip
import io
import json
from pathlib import Path
import shutil

from runtime.link.pipeline import ROOT
from runtime.link.source_module import compile_units
from runtime.process.scheduler_assembly_check import COMPLETE_ROOTS, COMPLETE_OWNERS


class Coexist:
    def __init__(self, args, work, out, run, session):
        self.session = session
        self.targets = {e['source']: e['target'] for e in json.loads(
            (args.scheduler_module.parent/'versions.json').read_text())['versions'][0]['entries']}
        self.effects = {}
        fixtures = ROOT/'tests/scheduler-views'
        self.affinity = work/'affinity-workload'
        for name in ['affinity', 'fair', 'priority']:
            run(name+'-build', ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static', fixtures/(name+'.c'), '-o', work/(name+'-workload')])
            (out/('scheduler-'+name+'.c.gz')).write_bytes(gzip.compress((fixtures/(name+'.c')).read_bytes()))
        observer = work/'scheduler-observer'; observer.mkdir(exist_ok=True)
        for name in ['trace.c', 'trace.h']:
            shutil.copyfile(fixtures/name, observer/name)
            (out/('scheduler-'+name+'.gz')).write_bytes(gzip.compress((fixtures/name).read_bytes()))
        (observer/'Makefile').write_text('obj-m := rt_sched_trace.o\nrt_sched_trace-y := trace.o\n')
        run('scheduler-observer-build', ['make', '-s', '-C', args.source, 'O='+str(args.build.resolve()), 'M='+str(observer), 'LLVM=-18', 'modules'])
        version = json.loads((args.scheduler_module.parent/'versions.json').read_text())['versions'][0]
        from runtime.process import retained_sources
        retained = retained_sources.inputs(args, 'scheduler')
        for i, unit in enumerate(version['translation_units']):
            used = [e['source'] for e in unit['entries'] if e['source'] in COMPLETE_ROOTS]
            if not used: continue
            unit_work = work/('scheduler-'+str(i)); unit_out = out/('scheduler-'+str(i))
            unit_work.mkdir(exist_ok=True); unit_out.mkdir(exist_ok=True)
            def unit_run(label, command, cwd=None): return run('scheduler-'+str(i)+'-'+label, command, cwd)
            if retained is not None:
                bodies = [retained_sources.prepare(retained[i], unit_work, unit_out, unit_run)]
            else:
                _, bodies = compile_units(build=args.build.resolve(), recipe=Path(unit['recipe']),
                    units=[('original', Path(unit['source_file']).read_text())], work=unit_work, out=unit_out, run=unit_run)
            self.effects.update({root: str(bodies[0]) for root in used})
        for root in COMPLETE_ROOTS: session.baseline(root, self.effects[root])
        self.files = ['rt_sched_private.ko='+str(args.scheduler_module.resolve()),
                      'rt_sched_trace.ko='+str(observer/'rt_sched_trace.ko'),
                      *[name+'-workload='+str(work/(name+'-workload')) for name in ['affinity', 'fair', 'priority']]]
        (out/'object_scheduler_check.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))

    def name(self, order, owner): return order+'-'+owner

    def observe(self, order, stage):
        actor = order+'-sched-'+stage
        s = self.session
        s.execute(['/affinity-workload', actor, 'group', '4'], stdout='/output/'+actor+'.csv')
        s.execute(['/bin/busybox', 'mv', '/output/trace.csv', '/output/'+actor+'-trace.csv'])
        s.execute(['/fair-workload', 'original'], stdout='/output/'+actor+'-identity.csv')

    def start(self, order):
        s = self.session
        s.execute(['/bin/busybox', 'insmod', '/rt_sched_private.ko'])
        s.execute(['/bin/busybox', 'insmod', '/rt_sched_trace.ko',
                   'methods='+','.join(self.targets[root] for root in COMPLETE_ROOTS), 'children=1'])
        self.observe(order, 'original')
        for owner in dict.fromkeys(COMPLETE_OWNERS):
            bindings = [dict(function=root, replacement=self.targets[root], source=self.effects[root], source_function=root)
                        for root, own in zip(COMPLETE_ROOTS, COMPLETE_OWNERS) if own == owner]
            name = self.name(order, owner)
            s.link(name, bindings, backend='native', module='rt_sched_private', shared_object=owner)
            s.select(name).status(name)
        s.execute(['/priority-workload', 'pinned'])

    def partial(self, order):
        s = self.session
        for owner in ['dl_sched_class', 'fair_sched_class']:
            s.unlink(self.name(order, owner), retirement_wait_ms=10000).status(self.name(order, owner))
        self.observe(order, 'rt-only')
        s.execute(['/priority-workload', 'pinned'])

    def finish(self, order):
        s = self.session
        s.unlink(self.name(order, 'rt_sched_class'), retirement_wait_ms=10000).status(self.name(order, 'rt_sched_class'))
        self.observe(order, 'restored')
        s.execute(['/bin/busybox', 'rmmod', 'rt_sched_trace']).execute(['/priority-workload', 'unload'])
        for owner in dict.fromkeys(COMPLETE_OWNERS): s.status(self.name(order, owner), release_wait_ms=5000)

    @staticmethod
    def report(raw):
        def read(path): return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()
        def table(path): return list(csv.DictReader(io.StringIO(read(path))))
        output = raw/'session/object-link'; native = raw/'native/native'
        reference = table(native/'affinity.csv')
        if read(native/'affinity.rc').strip() != '0' or len(reference) != 12:
            raise ValueError('native scheduler lifecycle failed')
        tasks = []; traces = []; identities = []; methods = []
        for order in ['inode', 'socket']:
            addresses = {root: set() for root in COMPLETE_ROOTS}
            stages = [('original', set()), ('selected', set(COMPLETE_OWNERS)), ('rt-only', {'rt_sched_class'})]
            if order == 'socket': stages.append(('objects-retired', {'rt_sched_class'}))
            stages.append(('restored', set()))
            for stage, active in stages:
                actor = order+'-sched-'+stage
                rows = table(output/(actor+'.csv'))
                if rows != reference or any(row[key] != value for row in rows for key, value in
                    dict(children='16', wakeups='64', affinity_checks='80', policy_checks='64', checksums='64').items()):
                    raise ValueError('scheduler lifecycle differs: '+actor)
                tasks += [dict(order=order, stage=stage, **row) for row in rows]
                hits = table(output/(actor+'-trace.csv'))
                if [(int(r['method']), int(r['cpu'])) for r in hits] != [(i, cpu) for i in range(4) for cpu in range(4)]:
                    raise ValueError('incomplete scheduler trace')
                for i, (root, owner) in enumerate(zip(COMPLETE_ROOTS, COMPLETE_OWNERS)):
                    values = [r for r in hits if int(r['method']) == i]
                    calls = sum(int(r['calls']) for r in values)
                    if bool(calls) != (owner in active) or any(not int(r['address']) or int(r['calls']) < 0 for r in values):
                        raise ValueError('scheduler journal did not follow selection: '+actor+' '+root)
                    if root == 'task_fork_fair' and calls != (192 if owner in active else 0):
                        raise ValueError('fair fork count differs')
                    addresses[root].update(r['address'] for r in values)
                    methods.append(dict(order=order, stage=stage, function=root, owner=owner, selected=owner in active, calls=calls))
                traces += [dict(order=order, stage=stage, function=COMPLETE_ROOTS[int(row['method'])], **row) for row in hits]
                identity = table(output/(actor+'-identity.csv'))
                if len(identity) != 12 or any(row[key] != value for row in identity for key, value in
                    dict(order='1', tables_unchanged='1', original_rq='1', errors='0', target='0').items()):
                    raise ValueError('class table or runqueue identity differs')
                identities += [dict(round=order, stage=stage, **row) for row in identity]
            if any(len(values) != 1 for values in addresses.values()): raise ValueError('scheduler probe address moved within round')
        events = [json.loads(line) for line in read(output/'object-session.jsonl').splitlines()]
        prepared = [e for e in events if e['op'] == 'prepare_global']
        expected = [(order+'-'+owner, COMPLETE_OWNERS.count(owner), 1) for order in ['inode', 'socket'] for owner in dict.fromkeys(COMPLETE_OWNERS)]
        if [(e['name'], e['compared_versions'], e['kernel_publications']) for e in prepared] != expected:
            raise ValueError('scheduler class journal incomplete')
        statuses = [e for e in events if e['op'] == 'status' and e['name'].endswith('_sched_class')]
        if [e['code_units_alive'] for e in statuses] != ([1]*6+[0]*3)*2 or [e['controller_journal_open'] for e in statuses] != ([True]*3+[False]*6)*2:
            raise ValueError('scheduler lifetime differs')
        plan = json.loads(read(raw/'session/input-plan.json'))['commands']
        wait_requested = any(command.get('retirement_wait_ms', 0) for command in plan)
        retired = [e for e in events if e['op'] == 'close_view' and e['name'].endswith('_sched_class')]
        if wait_requested and (len(retired) != 6 or any(e.get('retirement_stage') != 'closed' or e.get('retirement_attempts', 0) < 1 for e in retired)):
            raise ValueError('scheduler retirement audit did not complete')
        # Reconcile session ordering: scheduler code disappears while the inode
        # round still retains object code; the socket round tests the reverse.
        def step(op, name, **fields):
            matches = [e['step'] for e in events if e['op'] == op and e.get('name') == name and all(e.get(k) == v for k, v in fields.items())]
            if not matches: raise ValueError('missing lifetime record: '+name)
            return min(matches)
        lifetimes = []
        for order in ['inode', 'socket']:
            object_step = step('status', order+'-keep', code_units_alive=0)
            scheduler_step = step('status', order+'-rt_sched_class', code_units_alive=0)
            if (scheduler_step < object_step) != (order == 'inode'): raise ValueError('retirement order differs')
            lifetimes.append(dict(order=order, object_released_step=object_step, scheduler_released_step=scheduler_step,
                                  first_released='scheduler' if order == 'inode' else 'object', verdict='pass'))
        extract = raw/'extract'
        for name, rows in [('scheduler-tasks', tasks), ('scheduler-traces', traces), ('scheduler-methods', methods),
                           ('scheduler-identity', identities), ('scheduler-native', reference), ('independent-retirement', lifetimes)]:
            with (extract/(name+'.csv')).open('w') as stream:
                writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
        return dict(class_journals=len(prepared), scheduler_bindings=sum(e['compared_versions'] for e in prepared),
                    scheduler_observations=len(tasks), scheduler_children=sum(int(r['children']) for r in tasks),
                    scheduler_pipe_exchanges=sum(int(r['wakeups']) for r in tasks), scheduler_probe_hits=sum(r['calls'] for r in methods),
                    scheduler_observed_names=len({r['function'] for r in methods if r['calls']}),
                    independent_retirement_orders=len(lifetimes), new_ebpf_admissions=0, **(dict(retirement_attempts=sum(e['retirement_attempts'] for e in retired)) if wait_requested else {}))
