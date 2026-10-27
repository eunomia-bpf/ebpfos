"""Compare record-initialized procfs inode bindings through both interfaces."""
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

ACTORS = ['keep', 'revoke']
KINDS = ['fd', 'fdinfo', 'map_files', 'net', 'ns', 'cwd', 'task', 'comm']
NEW_TABLES = ['proc_fd_inode_operations', 'proc_fdinfo_inode_operations', 'proc_map_files_inode_operations', 'proc_net_inode_operations', 'proc_ns_dir_inode_operations', 'proc_pid_link_inode_operations', 'proc_task_inode_operations', 'proc_tid_comm_inode_operations']


def report(raw):
    def read(path): return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()
    output = raw/'session/object-link'; native = raw/'native/native'
    events = [json.loads(line) for line in read(output/'object-session.jsonl').splitlines()]
    if any(e['errno'] for e in events): raise ValueError('procfs session failed')
    records = json.loads(read(raw/'session/operations-tables.json'))['tables']
    selected = [r['symbol'] for r in records if r['eligible'] and 'proc_nochmod_setattr' in r['methods']]
    if not set(NEW_TABLES) <= set(selected): raise ValueError('record-initialized tables were refused')
    if [e['operations_tables'] for e in events if e['op'] == 'prepare'] != [len(selected)]*2: raise ValueError('procfs tables were not prepared')
    if [e['code_units_alive'] for e in events if e['op'] == 'status'] != [1,1,1,1,0,0]: raise ValueError('procfs inode code ownership differs')
    observations = []; references = []
    for actor, count in [('global', 1), ('keep', 18), ('revoke', 18)]:
        rows = list(csv.DictReader(io.StringIO(read(output/(actor+'.csv')))))
        original = list(csv.DictReader(io.StringIO(read(native/(actor+'.csv')))))
        if len(rows) != count or len(original) != count or read(native/(actor+'.rc')).strip() != '0': raise ValueError('incomplete procfs observations')
        for row, reference in zip(rows, original):
            if any(row[k] != reference[k] for k in row if k not in ['method', 'operations', 'inode']): raise ValueError('native procfs result differs: '+actor+' '+row['kind']+' '+row['stage'])
            if any(row[k] != v for k, v in dict(denied_calls='64', empty_calls='64', errors='0', has_mm='0').items()): raise ValueError('procfs worker failed')
            observations.append(dict(actor=actor, **row)); references.append(dict(actor=actor, **reference))
    baseline = observations[0]
    for row in observations:
        if row['kind'] == 'global-ns' and any(row[k] != baseline[k] for k in ['inode', 'operations', 'method']): raise ValueError('global procfs object changed')
    for actor in ACTORS:
        rows = [r for r in observations if r['actor'] == actor and r['kind'] in KINDS]
        first = {r['kind']: r for r in rows if r['stage'] == 'initial'}; after = {r['kind']: r for r in rows if r['stage'] == 'after-unlink'}
        if set(first) != set(KINDS) or set(after) != set(KINDS) or len({r['operations'] for r in first.values()}) != 8: raise ValueError('procfs inode tables alias')
        if len({r['method'] for r in first.values()}) != 1 or next(iter(first.values()))['method'] == baseline['method']: raise ValueError('procfs replacement aliases original')
        for kind in KINDS:
            if any(first[kind][k] != after[kind][k] for k in ['inode', 'operations']): raise ValueError('procfs object or private table identity changed')
            expected = first[kind]['method'] if actor == 'keep' else baseline['method']
            if after[kind]['method'] != expected: raise ValueError('procfs retained or revoked method differs')
    initial = [r for r in observations if r['stage'] == 'initial' and r['kind'] in KINDS]
    if len({r['inode'] for r in initial}) != 16 or len({r['operations'] for r in initial}) != 16 or len({r['method'] for r in initial}) != 2: raise ValueError('procfs views alias')
    for name in ['observer', 'observer-close']:
        if read(native/(name+'.rc')).strip() != '0': raise ValueError('native procfs observer failed')
    extract = raw/'extract'; extract.mkdir(exist_ok=True)
    for name, rows in [('observations', observations), ('native', references), ('sessions', [dict(step=e['step'], op=e['op'], errno=e['errno'], name=e.get('name', ''), operations_tables=e.get('operations_tables', ''), code_units_alive=e.get('code_units_alive', '')) for e in events])]:
        with (extract/(name+'.csv')).open('w') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
    return dict(operations=len(events), observations=len(observations), explicit_setattr_calls=sum(int(r['denied_calls'])+int(r['empty_calls']) for r in observations), native_observations=len(references), newly_exercised_tables=8, prepared_tables_per_view=len(selected), source_versions=2, new_ebpf_admissions=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'binding-ir', 'effects-reader', 'module', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--interface', choices=['library', 'command'], default='library')
    parser.add_argument('--binding-optimized-ir', type=Path)
    parser.add_argument('--binding-elf', type=Path)
    args = parser.parse_args(); source = args.source.resolve(); build = args.build.resolve(); work = args.work.resolve(); out = args.out.resolve()
    work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    def run(label, argv, cwd=None):
        argv = list(map(str, argv)); q = subprocess.run(argv, cwd=cwd, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv, rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode: raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-3000:])
        return q.stdout
    fixture = ROOT/'tests/inode-views'; names = ['proc-client.c', 'proc-device.c', 'proc-control.h']
    for path in [Path(__file__), *[fixture/name for name in names]]: (out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    libbpf = build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'; includes = sdk_includes(source, work, run); client = work/'proc-workload'
    run('workload-build', ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', '-D__EXPORTED_HEADERS__', '-static', '-I'+str(ROOT), *includes, fixture/'proc-client.c', libbpf, '-lelf', '-lz', '-lzstd', '-o', client])
    observer = work/'observer'; observer.mkdir(exist_ok=True)
    for name in ['proc-device.c', 'proc-control.h']: shutil.copyfile(fixture/name, observer/name)
    (observer/'Makefile').write_text('obj-m := rt_proc_observer.o\nrt_proc_observer-y := proc-device.o\n')
    run('observer-build', ['make', '-s', '-C', source, 'O='+str(build), 'M='+str(observer), 'LLVM=-18', 'modules'])
    versions = json.loads((args.module.parent/'versions.json').read_text())['versions']; unit = versions[0]; text = Path(unit['source_file']).read_text()
    if any(Path(v['source_file']).read_text() != text for v in versions): raise ValueError('diagnostic requires identical Linux source versions')
    _, effects = compile_units(build=build, recipe=Path(unit['recipe']), units=[('original', text)], work=work, out=out, run=run)
    targets = [v['entries'][0]['target'] for v in versions]; method = 'proc_nochmod_setattr'
    s = Session().baseline(method, effects[0]).execute(['/bin/busybox', 'insmod', '/rt_proc_versions.ko']).execute(['/bin/busybox', 'insmod', '/rt_proc_observer.ko']).execute(['/proc-workload', 'global'], stdout='/output/global.csv')
    for actor, target in zip(ACTORS, targets): s.link(actor, [dict(function=method, replacement=target, source=str(effects[0]), source_function=method)], backend='native', module='rt_proc_versions')
    for actor, target in zip(ACTORS, targets): s.spawn(actor, ['/proc-workload', 'hold', '/output/'+actor, target, target if actor == 'keep' else method], view=actor, ready=True, stdout='/output/'+actor+'.csv')
    s.unlink('keep').revoke('revoke').unlink('revoke').status('keep').status('revoke').execute(['/proc-workload', 'pinned'])
    s.execute(['/bin/busybox', 'touch', '/output/keep.release', '/output/revoke.release'])
    for actor in ACTORS: s.execute(['/proc-workload', 'wait', '/output/'+actor, 'done'])
    s.status('keep').status('revoke').execute(['/proc-workload', 'pinned']).execute(['/bin/busybox', 'touch', '/output/keep.finish', '/output/revoke.finish'])
    for actor in ACTORS: s.join(actor)
    s.execute(['/proc-workload', 'unload']).status('keep', release_wait_ms=5000).status('revoke', release_wait_ms=5000).execute(['/bin/busybox', 'rmmod', 'rt_proc_observer'])
    files = ['proc-workload='+str(client), 'rt_proc_versions.ko='+str(args.module.resolve()), 'rt_proc_observer.ko='+str(observer/'rt_proc_observer.ko')]
    configuration = dict(sdk=source, libbpf=libbpf, image=args.image.resolve(), binding_ir=args.binding_ir.resolve(), effects_reader=args.effects_reader.resolve(), differential_effects=True, mode='native-comparison', memory_mib=2048, timeout_seconds=1200, file=files)
    if args.binding_optimized_ir: configuration['binding_optimized_ir'] = args.binding_optimized_ir.resolve()
    if args.binding_elf: configuration['binding_elf'] = args.binding_elf.resolve()
    if args.interface == 'library': s.run(work=work/'session', out=out/'session', **configuration)
    else:
        command = ['python3', '-B', ROOT/'tools/rt.py', 'session', '--plan', s.write(work/'plan.json'), '--work', work/'session', '--out', out/'session']
        for key, value in configuration.items():
            if key == 'file':
                for item in value: command += ['--file', item]
            elif value is True: command += ['--'+key.replace('_', '-')]
            else: command += ['--'+key.replace('_', '-'), str(value)]
        run('command', command)
    native = out/'native'; native.mkdir(exist_ok=True)
    launch = '/bin/busybox insmod /rt_proc_observer.ko\necho $? > /output/observer.rc\n/proc-workload global > /output/global.csv\necho $? > /output/global.rc\n'
    for actor in ACTORS:
        launch += 'RT_WORKLOAD_READY_FD=3 /proc-workload hold /output/'+actor+' '+method+' '+method+' 3>/dev/null > /output/'+actor+'.csv 2> /output/'+actor+'.log &\nrt_proc_'+actor+'=$!\n/proc-workload wait /output/'+actor+' ready\n'
    launch += '/bin/busybox touch /output/keep.release /output/revoke.release\n'
    for actor in ACTORS: launch += '/proc-workload wait /output/'+actor+' done\n'
    launch += '/bin/busybox touch /output/keep.finish /output/revoke.finish\n'
    for actor in ACTORS: launch += 'wait "$rt_proc_'+actor+'"\necho $? > /output/'+actor+'.rc\n'
    launch += '/bin/busybox rmmod rt_proc_observer\necho $? > /output/observer-close.rc\n'
    guest(work/'native', native, args.image.resolve(), {'proc-workload': client, 'rt_proc_observer.ko': observer/'rt_proc_observer.ko', 'manager.o': work/'session/manager.o'}, launch, 'native', memory_mib=512, timeout_seconds=600)
    result = report(out); (out/'report.json').write_text(json.dumps(result, indent=2)+'\n'); print(json.dumps(result), flush=True)


if __name__ == '__main__': main()
