"""Compare tracefs directory bindings through the Session library and command."""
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

OBSERVATIONS = ['parent', 'global', 'keep', 'revoke', 'global-selected', 'cross', 'retained', 'revoked', 'parent-after']


def report(raw):
    def read(path): return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()
    output = raw/'session/object-link'; native = raw/'native/native'
    events = [json.loads(line) for line in read(output/'object-session.jsonl').splitlines()]
    if any(event['errno'] for event in events): raise ValueError('tracefs session failed')
    if [e['operations_tables'] for e in events if e['op'] == 'prepare'] != [3, 3]: raise ValueError('tracefs tables were not prepared')
    statuses = [e for e in events if e['op'] == 'status']
    if [e['code_units_alive'] for e in statuses] != [1, 1, 1, 0, 0]: raise ValueError('tracefs code ownership differs')
    observations = []; references = []
    for stage in OBSERVATIONS:
        row, = csv.DictReader(io.StringIO(read(output/(stage+'.csv'))))
        original, = csv.DictReader(io.StringIO(read(native/(stage+'.csv'))))
        if read(native/(stage+'.rc')).strip() != '0': raise ValueError('native tracefs workload failed')
        if any(row[key] != original[key] for key in row if key not in ['method', 'operations', 'inode']): raise ValueError('native tracefs state differs')
        if row['calls'] != '64' or row['errors'] != '0' or row['has_mm'] != '0': raise ValueError('tracefs worker failed')
        observations.append(dict(stage=stage, **row)); references.append(dict(stage=stage, **original))
    by_stage = {r['stage']: r for r in observations}
    for first, second in [('global', 'global-selected'), ('keep', 'cross'), ('keep', 'retained'), ('parent', 'parent-after')]:
        if any(by_stage[first][key] != by_stage[second][key] for key in ['inode', 'operations', 'method']): raise ValueError('tracefs object binding changed: '+first)
    if any(by_stage['revoke'][key] != by_stage['revoked'][key] for key in ['inode', 'operations']): raise ValueError('revocation changed inode or private table identity')
    if by_stage['global']['method'] != by_stage['revoked']['method']: raise ValueError('revocation did not restore the original method')
    if len({by_stage[s]['method'] for s in ['global', 'keep', 'revoke']}) != 3: raise ValueError('tracefs generations alias')
    if len({by_stage[s]['operations'] for s in ['global', 'keep', 'revoke']}) != 3: raise ValueError('tracefs tables alias')
    if by_stage['parent']['method'] != by_stage['global']['method']: raise ValueError('existing instance parent changed')
    for name in ['observer', 'mount', 'remove-global', 'remove-revoke', 'remove-keep', 'umount', 'observer-close']:
        if read(native/(name+'.rc')).strip() != '0': raise ValueError('native tracefs control failed: '+name)
    extract = raw/'extract'; extract.mkdir(exist_ok=True)
    for name, rows in [('observations', observations), ('native', references), ('sessions', [dict(step=e['step'], op=e['op'], errno=e['errno'], name=e.get('name', ''), operations_tables=e.get('operations_tables', ''), code_units_alive=e.get('code_units_alive', '')) for e in events])]:
        with (extract/(name+'.csv')).open('w') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
    return dict(operations=len(events), observations=len(observations), explicit_setattr_calls=sum(int(r['calls']) for r in observations), native_observations=len(references), source_versions=2, newly_exercised_table_symbols=1, new_ebpf_admissions=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'binding-ir', 'effects-reader', 'module', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--interface', choices=['library', 'command'], default='library')
    args = parser.parse_args(); source = args.source.resolve(); build = args.build.resolve(); work = args.work.resolve(); out = args.out.resolve()
    work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    def run(label, argv, cwd=None):
        argv = list(map(str, argv)); q = subprocess.run(argv, cwd=cwd, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv, rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode: raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-3000:])
        return q.stdout
    fixture = ROOT/'tests/inode-views'; names = ['tracefs-client.c', 'tracefs-device.c', 'tracefs-control.h']
    for path in [Path(__file__), *[fixture/name for name in names]]: (out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    libbpf = build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'; includes = sdk_includes(source, work, run); client = work/'tracefs-workload'
    run('workload-build', ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', '-D__EXPORTED_HEADERS__', '-static', *includes, fixture/'tracefs-client.c', '-o', client])
    observer = work/'observer'; observer.mkdir(exist_ok=True)
    for name in ['tracefs-device.c', 'tracefs-control.h']: shutil.copyfile(fixture/name, observer/name)
    (observer/'Makefile').write_text('obj-m := rt_tracefs_observer.o\nrt_tracefs_observer-y := tracefs-device.o\n')
    run('observer-build', ['make', '-s', '-C', source, 'O='+str(build), 'M='+str(observer), 'LLVM=-18', 'modules'])
    versions = json.loads((args.module.parent/'versions.json').read_text())['versions']; unit = versions[0]
    text = Path(unit['source_file']).read_text()
    if any(Path(v['source_file']).read_text() != text for v in versions): raise ValueError('diagnostic requires identical Linux source versions')
    _, effects = compile_units(build=build, recipe=Path(unit['recipe']), units=[('original', text)], work=work, out=out, run=run)
    targets = [version['entries'][0]['target'] for version in versions]; method = 'tracefs_setattr'
    s = Session().baseline(method, effects[0]).execute(['/bin/busybox', 'insmod', '/rt_tracefs_versions.ko']).execute(['/bin/busybox', 'insmod', '/rt_tracefs_observer.ko']).execute(['/tracefs-workload', 'mount'])
    def observe(stage, action, name, target, **options):
        s.execute(['/tracefs-workload', action, name, target], stdout='/output/'+stage+'.csv', **options)
    observe('parent', 'observe', '', method); observe('global', 'create', 'global', method)
    for actor, target in zip(['keep', 'revoke'], targets):
        s.link(actor, [dict(function=method, replacement=target, source=str(effects[0]), source_function=method)], backend='native', module='rt_tracefs_versions')
    observe('keep', 'create', 'keep', targets[0], view='keep'); observe('revoke', 'create', 'revoke', targets[1], view='revoke')
    observe('global-selected', 'observe', 'global', method, view='keep'); observe('cross', 'observe', 'keep', targets[0], view='revoke')
    s.unlink('keep').revoke('revoke').unlink('revoke').status('keep').status('revoke').execute(['/tracefs-workload', 'pinned'])
    observe('retained', 'observe', 'keep', targets[0]); observe('revoked', 'observe', 'revoke', method); observe('parent-after', 'observe', '', method)
    s.execute(['/tracefs-workload', 'remove', 'global']).execute(['/tracefs-workload', 'remove', 'revoke']).execute(['/tracefs-workload', 'pinned']).status('keep')
    s.execute(['/tracefs-workload', 'remove', 'keep']).execute(['/tracefs-workload', 'unload']).status('keep', release_wait_ms=5000).status('revoke', release_wait_ms=5000)
    s.execute(['/tracefs-workload', 'umount']).execute(['/bin/busybox', 'rmmod', 'rt_tracefs_observer'])
    files = ['tracefs-workload='+str(client), 'rt_tracefs_versions.ko='+str(args.module.resolve()), 'rt_tracefs_observer.ko='+str(observer/'rt_tracefs_observer.ko')]
    configuration = dict(sdk=source, libbpf=libbpf, image=args.image.resolve(), binding_ir=args.binding_ir.resolve(), effects_reader=args.effects_reader.resolve(), differential_effects=True, mode='native-comparison', memory_mib=2048, timeout_seconds=1200, file=files)
    if args.interface == 'library': s.run(work=work/'session', out=out/'session', **configuration)
    else:
        plan = s.write(work/'plan.json'); command = ['python3', '-B', ROOT/'tools/rt.py', 'session', '--plan', plan, '--work', work/'session', '--out', out/'session']
        for key, value in configuration.items():
            if key == 'file':
                for item in value: command += ['--file', item]
            elif value is True: command += ['--'+key.replace('_', '-')]
            else: command += ['--'+key.replace('_', '-'), str(value)]
        run('command', command)
    native = out/'native'; native.mkdir(exist_ok=True)
    launch = ''
    def native_exec(label, argv):
        nonlocal launch
        launch += ' '.join(argv)+' > /output/'+label+'.csv 2> /output/'+label+'.log\necho $? > /output/'+label+'.rc\n'
    native_exec('observer', ['/bin/busybox', 'insmod', '/rt_tracefs_observer.ko']); native_exec('mount', ['/tracefs-workload', 'mount'])
    for stage, action, name in [('parent', 'observe', '""'), ('global', 'create', 'global'), ('keep', 'create', 'keep'), ('revoke', 'create', 'revoke'), ('global-selected', 'observe', 'global'), ('cross', 'observe', 'keep'), ('retained', 'observe', 'keep'), ('revoked', 'observe', 'revoke'), ('parent-after', 'observe', '""')]:
        native_exec(stage, ['/tracefs-workload', action, name, method])
    for actor in ['global', 'revoke', 'keep']: native_exec('remove-'+actor, ['/tracefs-workload', 'remove', actor])
    native_exec('umount', ['/tracefs-workload', 'umount']); native_exec('observer-close', ['/bin/busybox', 'rmmod', 'rt_tracefs_observer'])
    guest(work/'native', native, args.image.resolve(), {'tracefs-workload': client, 'rt_tracefs_observer.ko': observer/'rt_tracefs_observer.ko'}, launch, 'native', memory_mib=512, timeout_seconds=600)
    result = report(out); (out/'report.json').write_text(json.dumps(result, indent=2)+'\n'); print(json.dumps(result), flush=True)


if __name__ == '__main__': main()
