"""Exercise an inode method whose direct callers belong to the same table."""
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

STAGES = ['original', 'first', 'restored-first', 'second', 'restored-second']
MODES = ['unlink', 'rename']


def report(raw):
    def read(path): return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()
    def table(path): return list(csv.DictReader(io.StringIO(read(path))))
    output = raw/'session/object-link'; native = raw/'native/native'
    events = [json.loads(line) for line in read(output/'object-session.jsonl').splitlines()]
    failures = [e for e in events if e['errno']]
    if [(e.get('name'), e['errno']) for e in failures] != [('wrong', -95)] or any(e.get('kernel_publications', 0) for e in failures): raise ValueError('shared inode owner refusal differs')
    prepared = [e for e in events if e['op'] == 'prepare_global' and not e['errno']]
    if [e['compared_versions'] for e in prepared] != [1,2] or any(e['kernel_publications'] != 1 for e in prepared): raise ValueError('shared inode generation was not prepared')
    statuses = [e for e in events if e['op'] == 'status']
    if [e['code_units_alive'] for e in statuses] != [1,1,1,1,0,0] or [e['controller_journal_open'] for e in statuses] != [True,True,False,False,False,False]: raise ValueError('shared inode code retirement differs')
    references = []; observations = []; traces = []; counts = []
    for mode in MODES:
        reference, = table(native/(mode+'.csv'))
        if read(native/(mode+'.rc')).strip() != '0': raise ValueError('native tmpfs workload failed')
        references.append(reference)
        native_trace = table(native/(mode+'-trace.csv'))
        if [sum(int(r['calls']) for r in native_trace if int(r['method']) == i) for i in range(3)] != [64,0,32]: raise ValueError('native direct and rename calls differ')
        for stage in STAGES:
            name = stage+'-'+mode; row, = table(output/(name+'.csv'))
            if any(row[k] != reference[k] for k in row if k not in ['inode', 'operations', 'method', 'target']): raise ValueError('native tmpfs results differ')
            if any(row[k] != v for k, v in dict(rounds='32', old_zero='32', held_data='32', published_data='32', table_unchanged='1').items()): raise ValueError('tmpfs state or table changed')
            hits = table(output/(name+'-trace.csv'))
            if [(int(r['method']),int(r['cpu'])) for r in hits] != [(i,cpu) for i in range(3) for cpu in range(4)]: raise ValueError('incomplete native entry trace')
            totals = [sum(int(r['calls']) for r in hits if int(r['method']) == i) for i in range(3)]
            expected = [64 if stage == 'first' else 0, 64 if stage == 'second' else 0, 32]
            if totals != expected: raise ValueError('direct/rename replacement calls differ: '+name+' '+str(totals))
            target = hits[0 if stage == 'first' else 4]['address'] if stage in ['first','second'] else '0'
            if row['target'] != target: raise ValueError('shared method entry was not switched/restored')
            observations.append(dict(stage=stage, **row)); traces += [dict(stage=stage, mode=mode, **r) for r in hits]
            counts.append(dict(stage=stage, mode=mode, first_calls=totals[0], second_calls=totals[1], rename_calls=totals[2]))
    if any(len({r[k] for r in observations}) != 1 for k in ['inode','operations','method']): raise ValueError('shared inode/table identity changed')
    for name in ['observer','trace','mount','umount','trace-close','observer-close']:
        if read(native/(name+'.rc')).strip() != '0': raise ValueError('native shared inode control failed: '+name)
    extract = raw/'extract'; extract.mkdir(exist_ok=True)
    for name, rows in [('observations', observations), ('native', references), ('traces', traces), ('calls', counts), ('sessions', [dict(step=e['step'], op=e['op'], errno=e['errno'], name=e.get('name',''), kernel_publications=e.get('kernel_publications',''), code_units_alive=e.get('code_units_alive','')) for e in events])]:
        with (extract/(name+'.csv')).open('w') as f:
            writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
    return dict(operations=len(events), observations=len(observations), native_observations=len(references), filesystem_rounds=320, replacement_calls=sum(r['first_calls']+r['second_calls'] for r in counts), renamed_target_rounds=160, generations=2, new_ebpf_admissions=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source','build','image','binding-ir','binding-optimized-ir','binding-elf','effects-reader','module','work','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--interface',choices=['library','command'],default='library')
    a=parser.parse_args();source=a.source.resolve();build=a.build.resolve();work=a.work.resolve();out=a.out.resolve();work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    def run(label,argv,cwd=None):
        argv=list(map(str,argv));p=subprocess.run(argv,cwd=cwd,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr))
        if p.returncode: raise RuntimeError(label+': '+p.stderr.decode(errors='replace')[-3000:])
        return p.stdout
    fixture=ROOT/'tests/inode-views';tracer=ROOT/'tests/scheduler-views'
    for path in [Path(__file__),*[fixture/name for name in ['shared-client.c','shared-device.c','shared-control.h']],tracer/'trace.c',tracer/'trace.h']:(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    includes=sdk_includes(source,work,run);client=work/'shared-inode-workload';libbpf=build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
    run('workload-build',['clang-18','-O2','-Wall','-Wextra','-Werror','-D__EXPORTED_HEADERS__','-static','-I'+str(ROOT),*includes,fixture/'shared-client.c','-o',client])
    modules=work/'observer';modules.mkdir(exist_ok=True)
    for name in ['shared-device.c','shared-control.h']:shutil.copyfile(fixture/name,modules/name)
    for name in ['trace.c','trace.h']:shutil.copyfile(tracer/name,modules/name)
    (modules/'Makefile').write_text('obj-m := rt_shared_inode.o rt_shared_trace.o\nrt_shared_inode-y := shared-device.o\nrt_shared_trace-y := trace.o\n')
    run('observer-build',['make','-s','-C',source,'O='+str(build),'M='+str(modules),'LLVM=-18','modules'])
    versions=json.load((a.module.parent/'versions.json').open())['versions'];unit=versions[0];text=Path(unit['source_file']).read_text()
    if any(Path(v['source_file']).read_text()!=text for v in versions):raise ValueError('diagnostic requires unchanged source generations')
    _,effects=compile_units(build=build,recipe=Path(unit['recipe']),units=[('original',text)],work=work,out=out,run=run)
    targets=[v['entries'][0]['target']for v in versions];method='shmem_unlink'
    binding=lambda index:[dict(function=method,replacement=targets[index],source=str(effects[0]),source_function=method)]
    s=Session().baseline(method,effects[0]).execute(['/bin/busybox','insmod','/rt_owned_versions.ko']).execute(['/bin/busybox','insmod','/rt_shared_inode.ko'])
    s.execute(['/bin/busybox','insmod','/rt_shared_trace.ko','methods='+','.join(targets+['shmem_rename2'])]).execute(['/shared-inode-workload','mount'])
    def observe(stage,target):
        for mode in MODES:s.execute(['/shared-inode-workload',mode,target,stage+'-'+mode],stdout='/output/'+stage+'-'+mode+'.csv')
    observe('original','original');s.link('wrong',binding(0),backend='native',module='rt_owned_versions',shared_object='sockfs_inode_ops',expect_errno=-95)
    for index,name in enumerate(['first','second']):s.link(name,binding(index),backend='native',module='rt_owned_versions',shared_object='shmem_dir_inode_operations').status(name)
    for index,name in enumerate(['first','second']):
        s.select(name);observe(name,targets[index]);s.unlink(name,retirement_wait_ms=10000);observe('restored-'+name,'original');s.status(name)
    s.execute(['/shared-inode-workload','umount']).execute(['/bin/busybox','rmmod','rt_shared_trace']).execute(['/bin/busybox','rmmod','rt_shared_inode']).execute(['/bin/busybox','rmmod','rt_owned_versions'])
    for name in ['first','second']:s.status(name,release_wait_ms=5000)
    files=['shared-inode-workload='+str(client),'rt_owned_versions.ko='+str(a.module.resolve()),'rt_shared_inode.ko='+str(modules/'rt_shared_inode.ko'),'rt_shared_trace.ko='+str(modules/'rt_shared_trace.ko')]
    config=dict(sdk=source,libbpf=libbpf,image=a.image.resolve(),binding_ir=a.binding_ir.resolve(),binding_optimized_ir=a.binding_optimized_ir.resolve(),binding_elf=a.binding_elf.resolve(),effects_reader=a.effects_reader.resolve(),differential_effects=True,mode='native-comparison',memory_mib=2048,timeout_seconds=1200,file=files)
    if a.interface=='library':s.run(work=work/'session',out=out/'session',**config)
    else:
        command=['python3','-B',ROOT/'tools/rt.py','session','--plan',s.write(work/'plan.json'),'--work',work/'session','--out',out/'session']
        for key,value in config.items():
            if key=='file':
                for item in value:command+=['--file',item]
            elif value is True:command+=['--'+key.replace('_','-')]
            else:command+=['--'+key.replace('_','-'),str(value)]
        run('command',command)
    native=out/'native';native.mkdir(exist_ok=True);launch=''
    def native_exec(name,argv):
        nonlocal launch
        launch+=' '.join(argv)+' > /output/'+name+'.csv 2> /output/'+name+'.log\necho $? > /output/'+name+'.rc\n'
    native_exec('observer',['/bin/busybox','insmod','/rt_shared_inode.ko']);native_exec('trace',['/bin/busybox','insmod','/rt_shared_trace.ko','methods=shmem_unlink,shmem_rmdir,shmem_rename2']);native_exec('mount',['/shared-inode-workload','mount'])
    for mode in MODES:native_exec(mode,['/shared-inode-workload',mode,'original',mode])
    native_exec('umount',['/shared-inode-workload','umount']);native_exec('trace-close',['/bin/busybox','rmmod','rt_shared_trace']);native_exec('observer-close',['/bin/busybox','rmmod','rt_shared_inode'])
    guest(work/'native',native,a.image.resolve(),{'shared-inode-workload':client,'rt_shared_inode.ko':modules/'rt_shared_inode.ko','rt_shared_trace.ko':modules/'rt_shared_trace.ko'},launch,'native',memory_mib=512,timeout_seconds=600)
    result=report(out);(out/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)


if __name__=='__main__':main()
