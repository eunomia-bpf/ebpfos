"""Check mixed inode/socket object bindings across exec and independent release."""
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
from runtime.link.sdk import sdk_includes
from runtime.link.source_module import compile_units
from tools.kvm_guest import guest

FUNCTIONS = ['anon_inode_setattr', 'sock_no_mmap']


def report(raw, *, scheduler=False):
    def read(path): return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()
    def table(path): return list(csv.DictReader(io.StringIO(read(path))))
    output = raw/'session/object-link'; native = raw/'native/native'
    observations = []; summaries = []; references = []
    for order in ['inode', 'socket']:
        if read(native/(order+'.rc')).strip() != '0': raise ValueError('native exec failed')
        reference = table(native/(order+'.csv'))
        if len(reference) != (36 if order == 'inode' else 31): raise ValueError('incomplete native lifecycle')
        references += [dict(order=order, **row) for row in reference]
        for actor in ['keep', 'revoke']:
            name = order+'-'+actor; rows = table(output/(name+'.csv'))
            if len(rows) != len(reference): raise ValueError('incomplete exec lifecycle: '+name)
            for row, original in zip(rows, reference):
                if any(row[key] != original[key] for key in row if key not in ['method', 'object']):
                    raise ValueError('native exec differs: '+name)
                if row['kind'] != 'descriptor' and (row['worker_calls'], row['worker_errors'], row['worker_has_mm']) != ('64', '0', '0'):
                    raise ValueError('worker did not follow object')
                observations.append(dict(order=order, actor=actor, **row))
            before = {(r['kind'], r['index']): r for r in rows if r['stage'] == 'before-exec'}
            after = [r for r in rows if r['stage'] == 'after-exec']
            if len(before) != 10 or len({r['object'] for r in before.values()}) != 10 or len(after) != 7:
                raise ValueError('missing or aliased created objects')
            originals = {r['kind']: r['method'] for r in rows if r['stage'] == 'new-after-exec'}
            if set(originals) != {'inode', 'socket'}: raise ValueError('missing global object controls')
            for row in rows:
                if row['stage'] not in ['after-exec', 'after-unlink', 'after-first-close']: continue
                old = before[(row['kind'], row['index'])]
                expected = originals[row['kind']] if actor == 'revoke' and row['stage'] != 'after-exec' else old['method']
                if row['object'] != old['object'] or row['method'] != expected or old['method'] == originals[row['kind']]:
                    raise ValueError('object identity or method changed: '+name)
            if {r['kind'] for r in rows if r['stage'] == 'after-first-close'} != ({'socket'} if order == 'inode' else {'inode'}):
                raise ValueError('wrong final resource class')
            summary, = table(output/(name+'.exec.csv'))
            if summary['pid_before'] != summary['pid_after'] or int(summary['pid_before']) <= 0 or (summary['closed_descriptors'], summary['inherited_descriptors']) != ('3', '7'):
                raise ValueError('exec descriptor/PID state differs')
            summaries.append(dict(order=order, actor=actor, **summary))
    events = [json.loads(line) for line in read(output/'object-session.jsonl').splitlines()]
    refused = [e for e in events if e['errno']]
    if len(refused) != 1 or refused[0].get('name') != 'abi' or refused[0]['errno'] != -91 or refused[0]['kernel_publications']:
        raise ValueError('mixed prototype refusal differs')
    if [e['operations_tables'] for e in events if e['op'] == 'prepare' and not e['errno']] != [5]*4:
        raise ValueError('mixed operations tables were not prepared')
    if [e['code_units_alive'] for e in events if e['op'] == 'status' and (not scheduler or e['name'].endswith(('-keep', '-revoke')))] != [1, 1, 1, 1, 0, 0]*2:
        raise ValueError('mixed code lifetime differs')
    extract = raw/'extract'; extract.mkdir(exist_ok=True)
    for name, rows in [('objects', observations), ('exec', summaries), ('native', references),
                       ('sessions', [dict(step=e['step'], op=e['op'], errno=e['errno'], name=e.get('name', ''), operations_tables=e.get('operations_tables', ''), code_units_alive=e.get('code_units_alive', ''), retirement_attempts=e.get('retirement_attempts', ''), retirement_stage=e.get('retirement_stage', '')) for e in events])]:
        with (extract/(name+'.csv')).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
    return dict(operations=len(events), observations=len(observations), worker_calls=sum(int(r['worker_calls']) for r in observations),
                exec_tasks=len(summaries), inherited_objects=28, closed_on_exec=12, native_observations=len(references),
                native_worker_calls=sum(int(r['worker_calls']) for r in references), new_executed_function_names=0)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'binding-ir', 'effects-reader', 'module', 'work', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--interface', choices=['library', 'command'], default='library')
    p.add_argument('--scheduler-module', type=Path, help='also exercise three shared class journals while object views retain code')
    p.add_argument('--binding-optimized-ir', type=Path)
    p.add_argument('--binding-elf', type=Path)
    p.add_argument('--memory-mib', type=int, default=2048)
    p.add_argument('--timeout-seconds', type=int, default=1800)
    p.add_argument('--source-inputs', type=Path, help='Original native-builder source IR lists for objects and scheduler')
    a = p.parse_args()
    if a.scheduler_module and not (a.binding_optimized_ir and a.binding_elf): p.error('--scheduler-module requires optimized IR and ELF')
    work = a.work.resolve(); out = a.out.resolve(); source = a.source.resolve(); build = a.build.resolve()
    work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    def run(label, command, cwd=None):
        command = list(map(str, command)); q = subprocess.run(command, cwd=cwd, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command, rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode: raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-3000:])
        return q.stdout
    for path in [Path(__file__), ROOT/'tests/object-exec/workload.c']:
        (out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    libbpf = build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'; includes = sdk_includes(source, work, run)
    client = work/'object-exec-workload'
    run('client-build', ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', '-D__EXPORTED_HEADERS__', '-static', '-I'+str(ROOT), *includes,
                         ROOT/'tests/object-exec/workload.c', libbpf, '-lelf', '-lz', '-lzstd', '-o', client])
    observers = {}
    for kind in ['inode', 'socket']:
        directory = work/(kind+'-observer'); directory.mkdir(exist_ok=True)
        for name in ['device.c', 'control.h']: shutil.copyfile(ROOT/('tests/'+kind+'-views')/name, directory/name)
        (directory/'Makefile').write_text('obj-m := rt_'+kind+'_observer.o\nrt_'+kind+'_observer-y := device.o\n')
        run(kind+'-observer-build', ['make', '-s', '-C', source, 'O='+str(build), 'M='+str(directory), 'LLVM=-18', 'modules'])
        observers['rt_'+kind+'_observer.ko'] = directory/('rt_'+kind+'_observer.ko')
        for name in ['device.c', 'control.h']:(out/(kind+'-'+name+'.gz')).write_bytes(gzip.compress((directory/name).read_bytes()))
    versions = json.loads((a.module.parent/'versions.json').read_text())['versions']; effects = {}
    from runtime.process import retained_sources
    retained = retained_sources.inputs(a, 'objects')
    for i, unit in enumerate(versions[0]['translation_units']):
        unit_work = work/str(i); unit_out = out/str(i); unit_work.mkdir(exist_ok=True); unit_out.mkdir(exist_ok=True)
        def unit_run(label, command, cwd=None): return run(str(i)+'-'+label, command, cwd)
        if retained is not None:
            compiled = [retained_sources.prepare(retained[i], unit_work, unit_out, unit_run)]
        else:
            _, compiled = compile_units(build=build, recipe=Path(unit['recipe']), units=[('original', Path(unit['source_file']).read_text())], work=unit_work, out=unit_out, run=unit_run)
        for e in unit['entries']: effects[e['source']] = str(compiled[0])
    targets = [{e['source']: e['target'] for e in version['entries']} for version in versions]
    def bindings(index): return [dict(function=f, replacement=targets[index][f], source=effects[f], source_function=f) for f in FUNCTIONS]
    s = Session()
    for f in FUNCTIONS: s.baseline(f, effects[f])
    for name in observers: s.execute(['/bin/busybox', 'insmod', '/'+name])
    scheduler = None
    if a.scheduler_module:
        from runtime.process.object_scheduler_check import Coexist
        scheduler = Coexist(a, work, out, run, s)
    for round_index, order in enumerate(['inode', 'socket']):
        if scheduler: scheduler.start(order)
        s.execute(['/bin/busybox', 'insmod', '/rt_object_versions.ko'])
        if not round_index:
            wrong = bindings(0); wrong[1]['replacement'] = targets[0][FUNCTIONS[0]]
            s.link('abi', wrong, backend='native', module='rt_object_versions', expect_errno=-91)
        for index, actor in enumerate(['keep', 'revoke']):
            name = order+'-'+actor; after = targets[index] if actor == 'keep' else {f: f for f in FUNCTIONS}
            s.link(name, bindings(index), backend='native', module='rt_object_versions')
            s.spawn(name, ['/object-exec-workload', 'create', *[targets[index][f] for f in FUNCTIONS], *[after[f] for f in FUNCTIONS], '/output/'+name, order, 'bound'], view=name, ready=True, stdout='/output/'+name+'.csv')
        if scheduler: scheduler.observe(order, 'selected')
        keep, revoke = order+'-keep', order+'-revoke'
        s.revoke(revoke).unlink(keep).unlink(revoke).status(keep).status(revoke).execute(['/object-exec-workload', 'pinned'])
        if scheduler: scheduler.partial(order)
        for suffix, action in [('release', 'first'), ('last', 'closed')]:
            paths = ['/output/'+name+'.'+suffix for name in [keep, revoke]]
            s.execute(['/bin/busybox', 'touch', *paths]).execute(['/object-exec-workload', 'wait', *['/output/'+name+'.'+action for name in [keep, revoke]]])
            if suffix == 'release':
                s.status(keep).status(revoke).execute(['/object-exec-workload', 'pinned'])
                if scheduler and order == 'inode': scheduler.finish(order)
        s.execute(['/object-exec-workload', 'unload']).status(keep, release_wait_ms=5000).status(revoke, release_wait_ms=5000)
        if scheduler and order == 'socket':
            scheduler.observe(order, 'objects-retired')
            scheduler.finish(order)
        s.execute(['/object-exec-workload', 'alive', '/output/'+keep+'.closed', '/output/'+revoke+'.closed'])
        s.execute(['/bin/busybox', 'touch', '/output/'+keep+'.finish', '/output/'+revoke+'.finish']).join(keep).join(revoke)
    for name in observers: s.execute(['/bin/busybox', 'rmmod', name[:-3]])
    files = ['object-exec-workload='+str(client), 'rt_object_versions.ko='+str(a.module.resolve())]+[name+'='+str(path) for name, path in observers.items()]
    if scheduler: files += scheduler.files
    configuration = dict(sdk=source, libbpf=libbpf, image=a.image.resolve(), binding_ir=a.binding_ir.resolve(), effects_reader=a.effects_reader.resolve(),
                         differential_effects=True, mode='native-comparison', memory_mib=a.memory_mib, timeout_seconds=a.timeout_seconds, file=files)
    if scheduler: configuration.update(binding_optimized_ir=a.binding_optimized_ir, binding_elf=a.binding_elf)
    if a.interface == 'library': s.run(work=work/'session', out=out/'session', **configuration)
    else:
        plan = s.write(work/'plan.json'); command = ['python3', '-B', ROOT/'tools/rt.py', 'session', '--plan', plan, '--work', work/'session', '--out', out/'session']
        for key, value in configuration.items():
            if key == 'file':
                for item in value: command += ['--file', item]
            elif value is True: command += ['--'+key.replace('_', '-')]
            else: command += ['--'+key.replace('_', '-'), str(value)]
        run('command', command)
    native = out/'native'; native.mkdir(exist_ok=True)
    launch = ''.join('/bin/busybox insmod /'+name+'\necho $? > /output/'+name+'.rc\n' for name in observers)
    for order in ['inode', 'socket']:
        prefix = '/output/native-'+order
        launch += '/object-exec-workload create anon_inode_setattr sock_no_mmap anon_inode_setattr sock_no_mmap '+prefix+' '+order+' native > /output/'+order+'.csv 2> /output/'+order+'.log &\nrt_exec_pid=$!\n'
        for marker, release in [('ready', 'release'), ('first', 'last'), ('closed', 'finish')]:
            launch += '/object-exec-workload wait '+prefix+'.'+marker+'\n/bin/busybox touch '+prefix+'.'+release+'\n'
        launch += 'wait "$rt_exec_pid"\necho $? > /output/'+order+'.rc\n'
    if scheduler: launch += '/affinity-workload native group 4 > /output/affinity.csv 2> /output/affinity.log\necho $? > /output/affinity.rc\n'
    for name in observers: launch += '/bin/busybox rmmod '+name[:-3]+'\n'
    guest(work/'native', native, a.image.resolve(), {'object-exec-workload': client, **observers, **({'affinity-workload': scheduler.affinity} if scheduler else {})}, launch, 'native', memory_mib=512, timeout_seconds=180)
    result = report(out, scheduler=bool(scheduler))
    if scheduler: result.update(scheduler.report(out))
    (out/'report.json').write_text(json.dumps(result, indent=2)+'\n'); print(json.dumps(result), flush=True)


if __name__ == '__main__': main()
