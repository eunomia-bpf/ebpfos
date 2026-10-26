"""Observe exported-assembly native scheduler bodies in real task lifecycles."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import shutil
import subprocess

from runtime.link.api import Session
from runtime.link.pipeline import ROOT
from runtime.link.source_module import compile_units
from runtime.link.operations import shared_owners
from runtime.process import scheduler_group_check
from tools.kvm_guest import guest

ROOTS = ['task_fork_fair']
OWNERS = ['fair_sched_class']
COMPLETE_ROOTS = ['select_task_rq_dl', 'select_task_rq_rt', 'set_cpus_allowed_fair', 'task_fork_fair']
COMPLETE_OWNERS = ['dl_sched_class', 'rt_sched_class', 'fair_sched_class', 'fair_sched_class']


def report(raw, complete=False):
    def read(path):
        return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()

    def table(path):
        return list(csv.DictReader(io.StringIO(read(path))))

    output = raw/'session/object-link'; native = raw/'native/native'
    reference = table(native/'affinity.csv')
    if read(native/'affinity.rc').strip() != '0' or len(reference) != 12:
        raise ValueError('native task lifecycle failed')
    roots = COMPLETE_ROOTS if complete else ROOTS
    stages = {'original': [], 'dl': [0], 'after_dl': [], 'rt': [1], 'after_rt': [], 'fair': [2, 3], 'restored': []} if complete else {'original': [], 'selected': [0], 'restored': []}
    observations = []; traces = []
    for actor, selected in stages.items():
        rows = table(output/(actor+'.csv'))
        if rows != reference:
            raise ValueError('native task lifecycle differs: '+actor)
        for row in rows:
            if any(row[k] != v for k, v in dict(children='16', wakeups='64', affinity_checks='80', policy_checks='64', checksums='64').items()):
                raise ValueError('incomplete task lifecycle: '+actor)
            observations.append(dict(actor=actor, **row))
        hits = table(output/(actor+'-trace.csv'))
        if [(r['method'], r['cpu']) for r in hits] != [(str(i), str(cpu)) for i in range(len(roots)) for cpu in range(4)]:
            raise ValueError('incomplete generation trace')
        for hit in hits:
            if not int(hit['address']) or bool(int(hit['calls'])) != (int(hit['method']) in selected):
                raise ValueError('generation did not follow binding: '+actor)
            traces.append(dict(actor=actor, function=roots[int(hit['method'])], **hit))
        if len(roots)-1 in selected and sum(int(r['calls']) for r in hits if int(r['method']) == len(roots)-1) != 192:
            raise ValueError('fork body count differs')
        identity = table(output/(actor+'-identity.csv'))
        if len(identity) != 12 or any(r[k] != v for r in identity for k, v in dict(order='1', tables_unchanged='1', original_rq='1', errors='0').items()):
            raise ValueError('class identity changed')
    for method in range(len(roots)):
        if len({r['address'] for r in traces if int(r['method']) == method}) != 1:
            raise ValueError('generation probe moved')
    events = [json.loads(line) for line in read(output/'object-session.jsonl').splitlines()]
    refused = [e for e in events if e['op'] == 'prepare_global' and e['errno']]
    if [(e['name'], e['errno']) for e in refused] != [('wrong', -95), ('abi', -91)] or any(e['kernel_publications'] for e in refused):
        raise ValueError('owner/prototype refusal differs')
    if any(e['errno'] for e in events if e not in refused):
        raise ValueError('scheduler session failed')
    statuses = [e for e in events if e['op'] == 'status']
    if [e['code_units_alive'] for e in statuses] != ([1, 1, 1, 1, 1, 1, 0, 0, 0] if complete else [1, 0]):
        raise ValueError('generation lifetime differs')
    if complete and [e['controller_journal_open'] for e in statuses] != [True, False, True, False, True, False, False, False, False]:
        raise ValueError('class journals did not retire separately')
    extract = raw/'extract'; extract.mkdir(exist_ok=True)
    for name, rows in [('tasks', observations), ('traces', traces), ('native', reference),
                       ('sessions', [dict(step=e['step'], op=e['op'], errno=e['errno'], name=e.get('name', ''), code_units_alive=e.get('code_units_alive', '')) for e in events])]:
        with (extract/(name+'.csv')).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
    return dict(operations=len(events), observations=len(observations), children=sum(int(r['children']) for r in observations),
                wakeups=sum(int(r['wakeups']) for r in observations), observed_native_bodies=len(roots), cpus=4,
                replacement_probe_hits=sum(int(r['calls']) for r in traces), native_children=sum(int(r['children']) for r in reference))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'binding-ir', 'binding-optimized-ir', 'binding-elf', 'effects-reader', 'module', 'work', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--interface', choices=['library', 'command'], default='library')
    kinds = p.add_mutually_exclusive_group()
    kinds.add_argument('--complete', action='store_true', help='exercise the four prepared assembly-import methods across three class journals')
    kinds.add_argument('--group', action='store_true', help='install all prepared methods through overlapping class journals')
    p.add_argument('--memory-mib', type=int, default=2048, help='binding guest RAM for complete source contracts')
    p.add_argument('--timeout-seconds', type=int, default=600, help='guest watchdog including complete result export')
    p.add_argument('--lifecycle-from', type=Path, help='with --group, exercise every unobserved method in a previous methods CSV with guest-wide tracing, CPU hotplug and yields')
    a = p.parse_args(); work = a.work.resolve(); out = a.out.resolve()
    if a.lifecycle_from and not a.group: p.error('--lifecycle-from requires --group')
    source = a.source.resolve(); build = a.build.resolve()
    work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)

    def run(label, command, cwd=None):
        command = list(map(str, command)); q = subprocess.run(command, cwd=cwd, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command, rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode:
            raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-3000:])
        return q.stdout

    fixtures = ROOT/'tests/scheduler-views'
    for path in [Path(__file__), *fixtures.iterdir()]:
        if path.is_file(): (out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    for name in ['affinity', 'fair', 'priority']:
        run(name+'-build', ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static', fixtures/(name+'.c'), '-o', work/(name+'-workload')])
    observer = work/'observer'; observer.mkdir(exist_ok=True)
    for name in ['trace.c', 'trace.h']: shutil.copyfile(fixtures/name, observer/name)
    (observer/'Makefile').write_text('obj-m := rt_sched_trace.o\nrt_sched_trace-y := trace.o\n')
    run('observer-build', ['make', '-s', '-C', source, 'O='+str(build), 'M='+str(observer), 'LLVM=-18', 'modules'])
    roots = COMPLETE_ROOTS if a.complete else ROOTS; owners = COMPLETE_OWNERS if a.complete else OWNERS
    version = json.loads((a.module.parent/'versions.json').read_text())['versions'][0]
    targets = {e['source']: e['target'] for e in version['entries']}; effects = {}
    if a.group:
        records = shared_owners(a.binding_ir, a.binding_optimized_ir, a.binding_elf, work, out, run)
        roots = sorted(targets)
        if a.lifecycle_from:
            previous = list(csv.DictReader(a.lifecycle_from.open()))
            observed = {row['function'] for row in previous if row['observed'] == 'True' or row['previously_observed'] == 'True'}
            roots = sorted((set(roots)-observed) | {'update_curr_fair'})
            (out/'previous-methods.csv.gz').write_bytes(gzip.compress(a.lifecycle_from.read_bytes()))
        owners = []
        for root in roots:
            matching = {r['table'] for r in records if r['function'] == root and r['eligible']}
            if len(matching) != 1: raise ValueError('module method lacks one admitted owner: '+root)
            owners.append(matching.pop())
        (out/'group.json.gz').write_bytes(gzip.compress(json.dumps(dict(roots=roots, owners=owners, lifecycle=bool(a.lifecycle_from), observation_scope='guest-window' if a.lifecycle_from else 'workload-and-children')).encode()))
        (out/'scheduler_group_check.py.gz').write_bytes(gzip.compress(Path(scheduler_group_check.__file__).read_bytes()))
    for i, unit in enumerate(version['translation_units']):
        used = [e['source'] for e in unit['entries'] if e['source'] in roots]
        if not used: continue
        unit_work = work/str(i); unit_out = out/str(i)
        unit_work.mkdir(exist_ok=True); unit_out.mkdir(exist_ok=True)
        def unit_run(label, command, cwd=None): return run(str(i)+'-'+label, command, cwd)
        _, bodies = compile_units(build=build, recipe=Path(unit['recipe']), units=[('unchanged', Path(unit['source_file']).read_text())], work=unit_work, out=unit_out, run=unit_run)
        effects.update({name: str(bodies[0]) for name in used})

    def binding(root, target=None):
        return dict(function=root, replacement=target or targets[root], source=effects[root], source_function=root)

    s = Session()
    for root in roots: s.baseline(root, effects[root])
    s.execute(['/bin/busybox', 'insmod', '/rt_sched_private.ko'])
    s.execute(['/bin/busybox', 'insmod', '/rt_sched_trace.ko', 'methods='+','.join(targets[root] for root in roots), *(['all_tasks=1'] if a.lifecycle_from else ['children=1'] if a.group else [])])

    def observe(actor):
        s.execute(['/affinity-workload', actor, *(['lifecycle', str(len(roots))] if a.lifecycle_from else ['group'] if a.group else ['all'] if a.complete else [])], stdout='/output/'+actor+'.csv')
        s.execute(['/bin/busybox', 'mv', '/output/trace.csv', '/output/'+actor+'-trace.csv'])
        if a.lifecycle_from: s.execute(['/bin/busybox', 'mv', '/output/hotplug.csv', '/output/'+actor+'-hotplug.csv'])
        fair_active = a.group and 'fair_sched_class' in dict(scheduler_group_check.stages(owners))[actor]
        s.execute(['/fair-workload', targets['update_curr_fair'] if fair_active else 'original'], stdout='/output/'+actor+'-identity.csv')

    observe('original')
    if a.group:
        scheduler_group_check.plan(s, roots, owners, binding, observe, targets, lifecycle=bool(a.lifecycle_from))
    else:
        append_partial_plan(s, roots, owners, binding, observe, targets, a.complete)
    s.execute(['/bin/busybox', 'rmmod', 'rt_sched_trace']).execute(['/priority-workload', 'unload'])
    for owner in dict.fromkeys(owners): s.status(owner, release_wait_ms=5000)
    if a.group: s.status('overlap', release_wait_ms=5000)
    configuration = dict(sdk=source, libbpf=build/'tools/bpf/resolve_btfids/libbpf/libbpf.a', image=a.image.resolve(), binding_ir=a.binding_ir.resolve(),
                         binding_optimized_ir=a.binding_optimized_ir.resolve(), binding_elf=a.binding_elf.resolve(), effects_reader=a.effects_reader.resolve(),
                         differential_effects=True, mode='native-comparison', memory_mib=a.memory_mib, timeout_seconds=a.timeout_seconds,
                         file=[*[name+'-workload='+str(work/(name+'-workload')) for name in ['affinity', 'fair', 'priority']],
                               'rt_sched_private.ko='+str(a.module.resolve()), 'rt_sched_trace.ko='+str(observer/'rt_sched_trace.ko')])
    if a.interface == 'library':
        s.run(work=work/'session', out=out/'session', **configuration)
    else:
        plan = s.write(work/'plan.json'); command = ['python3', '-B', ROOT/'tools/rt.py', 'session', '--plan', plan, '--work', work/'session', '--out', out/'session']
        for key, value in configuration.items():
            if key == 'file':
                for item in value: command += ['--file', item]
            elif value is True: command += ['--'+key.replace('_', '-')]
            else: command += ['--'+key.replace('_', '-'), str(value)]
        run('command', command)
    native = out/'native'; native.mkdir(exist_ok=True)
    guest(work/'native', native, a.image.resolve(), {'affinity-workload': work/'affinity-workload'},
          '/affinity-workload native'+(' lifecycle '+str(len(roots)) if a.lifecycle_from else ' group' if a.group else ' all' if a.complete else '')+' > /output/affinity.csv 2> /output/affinity.log\necho $? > /output/affinity.rc\n',
          'native', memory_mib=512, timeout_seconds=120)
    result = scheduler_group_check.report(out) if a.group else report(out, a.complete)
    (out/'report.json').write_text(json.dumps(result, indent=2)+'\n'); print(json.dumps(result), flush=True)


def append_partial_plan(s, roots, owners, binding, observe, targets, complete):
    s.link('wrong', [binding(roots[0])], backend='native', module='rt_sched_private', shared_object='fair_sched_class' if complete else 'dl_sched_class', expect_errno=-95)
    invalid = [binding(roots[-1], targets['get_rr_interval_fair'])]
    if complete: invalid.insert(0, binding('set_cpus_allowed_fair'))
    s.link('abi', invalid, backend='native', module='rt_sched_private', shared_object='fair_sched_class', expect_errno=-91)
    for owner in dict.fromkeys(owners):
        s.link(owner, [binding(root) for root, own in zip(roots, owners) if own == owner], backend='native', module='rt_sched_private', shared_object=owner)
        s.status(owner).select(owner)
        if complete:
            actor = {'dl_sched_class': 'dl', 'rt_sched_class': 'rt', 'fair_sched_class': 'fair'}[owner]
            observe(actor); s.execute(['/priority-workload', 'pinned']).unlink(owner)
            observe('restored' if actor == 'fair' else 'after_'+actor); s.status(owner)
    if not complete:
        observe('selected'); s.execute(['/priority-workload', 'pinned']).unlink(owners[0]); observe('restored')


if __name__ == '__main__': main()
