"""Exercise original process/thread lookup tables through held inode views in KVM."""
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


def report(raw):
    def read(path):return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()
    output,native=raw/'session/object-link',raw/'native/native'
    events=[json.loads(line)for line in read(output/'object-session.jsonl').splitlines()]
    failures=[e for e in events if e['errno']]
    if [(e.get('name'),e['errno'])for e in failures]!=[('wrong',-95)] or any(e['kernel_publications']for e in failures):raise ValueError('owner refusal differs')
    prepared=[e for e in events if e['op']=='prepare' and not e['errno']]
    if len(prepared)!=2 or any(e['kernel_publications']!=1 for e in prepared) or [e['compared_versions']for e in prepared]!=[2,4]:raise ValueError('two generations were not prepared')
    commands=json.loads(read(raw/'session/input-plan.json'))['commands']
    unload=next(i for i,c in enumerate(commands,1)if c.get('argv')==['/bin/busybox','rmmod','-w','rt_proc_base_versions'])
    exit_signal=next(i for i,c in enumerate(commands,1)if c.get('argv')==['/bin/busybox','touch','/output/keep.exit','/output/revoke.exit'])
    statuses=[e for e in events if e['op']=='status']
    if any(e['code_units_alive']!=(1 if e['step']<unload else 0)for e in statuses):raise ValueError('provider lifetime differs')
    retired={x['name']for e in events if unload<e['step'] for x in e.get('retired_source_views',[])}
    joins=[e['step']for e in events if e['op']=='join']
    if retired!={'keep','revoke'} or len(joins)!=2 or not exit_signal<min(joins)<=max(joins)<unload:raise ValueError('creator drain or final source retirement differs')
    observations=[];references=[]
    semantic=['stage','kind','cpu','calls','positive','negative','has_mm','vfs_checks']
    for actor,count in [('original',8),('keep',16),('revoke',16),('fresh',8)]:
        rows=list(csv.DictReader(io.StringIO(read(output/(actor+'.csv')))));refs=list(csv.DictReader(io.StringIO(read(native/(actor+'.csv')))))
        if len(rows)!=count or len(refs)!=count or read(native/(actor+'.rc')).strip()!='0':raise ValueError('incomplete observations: '+actor)
        for row,ref in zip(rows,refs):
            if any(row[k]!=ref[k]for k in semantic):raise ValueError('native result differs: '+actor)
            if any(row[k]!=v for k,v in dict(calls='64',positive='32',negative='32',has_mm='0',vfs_checks='1').items()):raise ValueError('worker or VFS failed')
            generation=0 if actor=='keep'else 1 if actor=='revoke'and row['stage']=='initial'else None
            # One per-CPU snapshot contains both inode kinds.
            expected=[64 if generation is not None and i//2==generation else 0 for i in range(4)]
            if [int(row['probe_'+str(i)])for i in range(4)]!=expected:raise ValueError('replacement probes differ: '+actor+' '+row['stage'])
            if any(int(ref['probe_'+str(i)])for i in range(4)):raise ValueError('native boot entered replacement')
            observations.append(dict(actor=actor,**row));references.append(dict(actor=actor,**ref))
        if actor in ['keep','revoke']:
            for kind in ['0','1']:
                own=[x for x in rows if x['kind']==kind];a,z=own[0],own[4]
                if any(a[k]!=z[k]for k in ['inode','operations']):raise ValueError('held object identity changed')
                if actor=='keep'and a['method']!=z['method']:raise ValueError('unlinked method changed')
    for kind in ['0','1']:
        a=next(x for x in observations if x['actor']=='keep'and x['kind']==kind);z=next(x for x in observations if x['actor']=='revoke'and x['kind']==kind)
        if any(a[k]==z[k]for k in ['inode','operations','method']):raise ValueError('distinct views alias')
    for name in ['observer','observer-close']:
        if read(native/(name+'.rc')).strip()!='0':raise ValueError('native control failed')
    extract=raw/'extract';extract.mkdir(exist_ok=True)
    for name,rows in [('observations',observations),('native',references),('sessions',[dict(step=e['step'],op=e['op'],errno=e['errno'],name=e.get('name',''),code_units_alive=e.get('code_units_alive',''),journal_open=e.get('controller_journal_open',''))for e in events])]:
        with(extract/(name+'.csv')).open('w')as f:
            writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
    return dict(operations=len(events),observations=len(observations),native_comparisons=len(references),worker_lookups=64*len(observations),positive=32*len(observations),negative=32*len(observations),replacement_probe_hits=1536,cpus=4,generations=2,methods=2,creators_drained_before_code_release=True,new_ebpf_admissions=0)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'binding-ir', 'binding-optimized-ir', 'binding-elf',
                 'effects-reader', 'module', 'work', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--interface', choices=['library', 'command'], default='library')
    p.add_argument('--prepared-fixtures', type=Path, help='Previously built unchanged diagnostic client/observer/trace directory')
    p.add_argument('--effects-ir', type=Path, help='Original source IR for the prepared diagnostic')
    a = p.parse_args()
    if bool(a.prepared_fixtures) != bool(a.effects_ir):p.error('--prepared-fixtures and --effects-ir are required together')
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def run(label, args, cwd=None):
        args = list(map(str, args))
        q = subprocess.run(args, cwd=cwd, capture_output=True)
        (out / (label + '.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args, rc=q.returncode)).encode() + b'\n' + q.stdout + q.stderr))
        if q.returncode:
            raise RuntimeError(label + ': ' + q.stderr.decode(errors='replace')[-3000:])
        return q.stdout

    fixture, trace_source = ROOT / 'tests/inode-views', ROOT / 'tests/scheduler-views'
    for path in [Path(__file__), *[fixture / n for n in ['proc-base.c', 'proc-base-device.c', 'proc-base-control.h']],
                 trace_source / 'trace.c', trace_source / 'trace.h']:
        (out / (path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes()))
    libbpf = a.build.resolve() / 'tools/bpf/resolve_btfids/libbpf/libbpf.a'
    if a.prepared_fixtures:
        prepared=a.prepared_fixtures.resolve()
        client,observer,trace=prepared/'proc-base-workload',prepared/'observer',prepared/'trace'
    else:
        client = work / 'proc-base-workload'
        includes = sdk_includes(a.source.resolve(), work, run)
        libbpf = a.build.resolve() / 'tools/bpf/resolve_btfids/libbpf/libbpf.a'
        run('workload-build', ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static', '-D__EXPORTED_HEADERS__',
                               '-I' + str(ROOT), *includes, fixture / 'proc-base.c', libbpf, '-lelf', '-lz', '-lzstd', '-o', client])
        observer, trace = work / 'observer', work / 'trace'
        observer.mkdir(exist_ok=True)
        trace.mkdir(exist_ok=True)
        for name in ['proc-base-device.c', 'proc-base-control.h']:
            shutil.copyfile(fixture / name, observer / name)
        (observer / 'Makefile').write_text('obj-m := rt_proc_base_observer.o\nrt_proc_base_observer-y := proc-base-device.o\nccflags-y += -I' + str(a.source.resolve() / 'fs/proc') + '\n')
        for name in ['trace.c', 'trace.h']:
            shutil.copyfile(trace_source / name, trace / name)
        (trace / 'Makefile').write_text('obj-m := rt_proc_base_trace.o\nrt_proc_base_trace-y := trace.o\n')
        for name, directory in [('observer', observer), ('trace', trace)]:
            run(name + '-build', ['make', '-s', '-C', a.source.resolve(), 'O=' + str(a.build.resolve()),
                                  'M=' + str(directory), 'LLVM=-18', 'modules'])
    versions = json.loads((a.module.parent / 'versions.json').read_text())['versions']
    roots = ['proc_tgid_base_lookup', 'proc_tid_base_lookup']
    if len(versions) != 2 or any([e['source'] for e in v['entries']] != roots for v in versions):
        raise ValueError('expected two proc base generations')
    targets = [[e['target'] for e in v['entries']] for v in versions]
    unit = versions[0]['translation_units'][0]
    if a.effects_ir:
        effects=[a.effects_ir.resolve()]
    else:
        _, effects = compile_units(build=a.build.resolve(), recipe=Path(unit['recipe']),
                                   units=[('unchanged', '#include '+json.dumps(unit['source_file'])+'\n')],
                                   work=work, out=out, run=run)
    s = Session()
    for root in roots:s.baseline(root, effects[0])
    s.execute(['/bin/busybox', 'insmod', '/rt_proc_base_versions.ko'])
    s.execute(['/bin/busybox', 'insmod', '/rt_proc_base_observer.ko'])
    s.execute(['/bin/busybox', 'insmod', '/rt_proc_base_trace.ko', 'methods=' + ','.join(t for version in targets for t in version), 'all_tasks=1'])

    def workload(*args):
        return ['/bin/busybox', 'env', 'RT_PROC_BASE_TRACE=1', '/proc-base-workload', *args]

    def binding(index):
        return [dict(function=root, replacement=target, source=str(effects[0]), source_function=root) for root,target in zip(roots,targets[index])]

    s.execute(workload('once', '/output/original', *roots, *roots), stdout='/output/original.csv')
    s.link('wrong', binding(0), backend='native', module='rt_proc_base_versions', shared_object='pidfs_inode_operations', expect_errno=-95)
    for index, actor in enumerate(['keep', 'revoke']):
        s.link(actor, binding(index), backend='native', module='rt_proc_base_versions')
        s.spawn(actor, workload('hold', '/output/' + actor, *targets[index], *(targets[index] if actor == 'keep' else roots)),
                view=actor, ready=True, stdout='/output/' + actor + '.csv')
    s.unlink('keep').revoke('revoke').unlink('revoke').status('keep').status('revoke')
    s.execute(['/bin/busybox', 'touch', '/output/keep.release'])
    s.execute(['/proc-base-workload', 'wait', '/output/keep', 'done'])
    s.execute(workload('once', '/output/fresh', *roots, *roots), stdout='/output/fresh.csv')
    s.execute(['/bin/busybox', 'touch', '/output/revoke.release'])
    s.execute(['/proc-base-workload', 'wait', '/output/revoke', 'done'])
    s.execute(['/bin/busybox', 'rmmod', 'rt_proc_base_trace']).status('keep').status('revoke')
    s.execute(['/proc-base-workload', 'pinned']).execute(['/bin/busybox', 'touch', '/output/keep.finish', '/output/revoke.finish'])
    for actor in ['keep', 'revoke']:
        s.execute(['/proc-base-workload', 'wait', '/output/' + actor, 'dropped'])
    for actor in ['keep', 'revoke']:
        s.status(actor, release_wait_ms=5000)
    s.execute(['/bin/busybox', 'touch', '/output/keep.exit', '/output/revoke.exit'])
    for actor in ['keep', 'revoke']:
        s.join(actor)
    # These are PID-backed objects. An earlier unload attempt while the
    # creators were still alive returned EBUSY despite closing held handles.
    # Drain their jobs before requiring final module release.
    s.execute(['/bin/busybox', 'rmmod', '-w', 'rt_proc_base_versions'])
    for actor in ['keep', 'revoke']:
        s.status(actor, release_wait_ms=5000)
    s.execute(['/bin/busybox', 'rmmod', 'rt_proc_base_observer'])
    files = ['proc-base-workload=' + str(client), 'rt_proc_base_versions.ko=' + str(a.module.resolve()),
             'rt_proc_base_observer.ko=' + str(observer / 'rt_proc_base_observer.ko'),
             'rt_proc_base_trace.ko=' + str(trace / 'rt_proc_base_trace.ko')]
    configuration = dict(sdk=a.source.resolve(), libbpf=a.build.resolve() / 'tools/bpf/resolve_btfids/libbpf/libbpf.a',
                         image=a.image.resolve(), binding_ir=a.binding_ir.resolve(), binding_optimized_ir=a.binding_optimized_ir.resolve(),
                         binding_elf=a.binding_elf.resolve(), effects_reader=a.effects_reader.resolve(),
                         differential_effects=True, mode='native-comparison', memory_mib=4096, timeout_seconds=1800, file=files)
    if a.interface == 'library':
        s.run(work=work / 'session', out=out / 'session', **configuration)
    else:
        command = ['python3', '-B', ROOT / 'tools/rt.py', 'session', '--plan', s.write(work / 'plan.json'),
                   '--work', work / 'session', '--out', out / 'session']
        for key, value in configuration.items():
            if key == 'file':
                for item in value:
                    command += ['--file', item]
            elif value is True:
                command += ['--' + key.replace('_', '-')]
            else:
                command += ['--' + key.replace('_', '-'), str(value)]
        run('command', command)
    native = out / 'native'
    native.mkdir(exist_ok=True)
    launch = '/bin/busybox insmod /rt_proc_base_observer.ko\necho $? > /output/observer.rc\n'
    launch += '/proc-base-workload once /output/original ' + ' '.join(roots+roots) + ' > /output/original.csv\necho $? > /output/original.rc\n'
    for actor in ['keep', 'revoke']:
        launch += '/proc-base-workload hold /output/' + actor + ' ' + ' '.join(roots+roots) + ' > /output/' + actor + '.csv 2> /output/' + actor + '.log &\nrt_ns_' + actor + '=$!\n/proc-base-workload wait /output/' + actor + ' ready\n'
    launch += '/bin/busybox touch /output/keep.release\n/proc-base-workload wait /output/keep done\n'
    launch += '/proc-base-workload once /output/fresh ' + ' '.join(roots+roots) + ' > /output/fresh.csv\necho $? > /output/fresh.rc\n'
    launch += '/bin/busybox touch /output/revoke.release\n/proc-base-workload wait /output/revoke done\n/bin/busybox touch /output/keep.finish /output/revoke.finish\n'
    for actor in ['keep', 'revoke']:
        launch += '/proc-base-workload wait /output/' + actor + ' dropped\n'
    launch += '/bin/busybox touch /output/keep.exit /output/revoke.exit\n'
    for actor in ['keep', 'revoke']:
        launch += 'wait "$rt_ns_' + actor + '"\necho $? > /output/' + actor + '.rc\n'
    launch += '/bin/busybox rmmod rt_proc_base_observer\necho $? > /output/observer-close.rc\n'
    guest(work / 'native', native, a.image.resolve(), {'proc-base-workload': client,
          'rt_proc_base_observer.ko': observer / 'rt_proc_base_observer.ko', 'manager.o': work / 'session/manager.o'}, launch, 'native', memory_mib=512, timeout_seconds=600)
    result = report(out)
    (out / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
