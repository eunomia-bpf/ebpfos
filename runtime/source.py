#!/usr/bin/env python3
"""Compile and verify an explicit source list, then use the shared named runtime.

All transformations, admission, entry preparation and switching use the existing
compiler/runtime tools. This orchestrator never extracts a whole-image batch.
"""
import argparse,gzip,hashlib,importlib.util,json,os,shutil,subprocess,sys
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RT=ROOT/'experiments/rt-live'

def packed(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(value).encode()))

def read(path):
    data=path.read_bytes()
    return json.loads(gzip.decompress(data)if path.suffix=='.gz'else data)

def configure(args):
    directory=args.compiler_source.resolve();sys.path.insert(0,str(directory))
    spec=importlib.util.spec_from_file_location('rt_scoped_compiler',directory/'run.py')
    wk=importlib.util.module_from_spec(spec);sys.modules[spec.name]=wk;spec.loader.exec_module(wk)
    wk.ROOT=ROOT;wk.TOOLS=ROOT/'tools/componentizer';wk.KERNEL_BUILD=args.btf.resolve().parent
    wk.BPF_CPU=args.bpf_cpu;wk.CACHE=None;wk.NATIVE_SET=args.native_set.resolve()
    wk.image_binary=lambda:args.image.resolve()
    from source_callsite_types import SourceCallsiteTypes
    wk.SOURCE_CALLSITE_TYPES=SourceCallsiteTypes(args.callsite_types)
    if args.native_units:
        from per_function_native import NativeUnits
        wk.NATIVE_UNITS=NativeUnits(args.native_units)
    return wk

def compile_one(wk,args,row):
    ident=str(row['id']);work=args.work/'compile'/ident;logs=args.out/'compile'/ident
    work.mkdir(parents=True,exist_ok=True);logs.mkdir(parents=True,exist_ok=True)
    source=args.work/'units'/(ident+'.bc');source.parent.mkdir(parents=True,exist_ok=True)
    data=Path(row['source']).read_bytes()
    source.write_bytes(gzip.decompress(data)if row['source'].endswith('.gz')else data)
    result=dict(row,source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),ready=False)
    previous=None
    def completed(stage,output):
        nonlocal previous
        if previous and previous!=output:previous.unlink()
        previous=output
    tools=args.compiler_tools.resolve();planned=wk.stages(tools,source,work)
    stage,diagnostic,obj=wk.lower(tools,source,work,logs,planned,completed)
    result.update(stage=stage,diagnostic=diagnostic)
    if obj is None:return result
    terminal=wk.final_lowered_unit(work,planned);load=work/'load';load.mkdir(exist_ok=True)
    def command(label,argv):
        argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True,
            env=dict(os.environ,EBPFOS_TYPE_BTF=str(args.btf.resolve())))
        packed(logs/(label+'.json.gz'),dict(argv=argv,rc=p.returncode,
            stdout=p.stdout.decode(errors='replace'),stderr=p.stderr.decode(errors='replace')))
        if p.returncode:
            result.update(stage=label,diagnostic=(p.stdout+p.stderr).decode(errors='replace'));return False
        return True
    if not command('load-driver',[tools/'driver','--input',terminal,'--entry',row['function'],
                   '--btf',args.btf,'--published-contracts','--out',load/'load.bc']):return result
    if not command('load-codegen',[tools/'bpf-codegen','-mtriple=bpf','-mcpu='+args.bpf_cpu,
                   '-filetype=obj',load/'load.bc','-o',load/'load.o']):return result
    fields=set()
    for label,unit in [('original',source),('final',load/'load.bc')]:
        if not command('fields-'+label,[tools/'field-tool','--input',unit,'--btf',args.btf,
            '--table',load/(label+'.scalar'),'--report',load/(label+'.sites'),
            '--load-table',load/(label+'.fields')]):return result
        fields.update((load/(label+'.fields')).read_text().splitlines()[1:])
    authority=load/'merged.fields';authority.write_text('function\tbtf_id\toffset\tsize\n'+''.join(x+'\n'for x in sorted(fields)))
    result.update(ready=True,stage='ready',terminal=str(terminal),object=str(load/'load.o'),
                  fields=str(authority),elf_sha256=hashlib.sha256((load/'load.o').read_bytes()).hexdigest(),
                  authority_sha256=hashlib.sha256(authority.read_bytes()).hexdigest())
    shutil.rmtree(work/'native-inventory',ignore_errors=True)
    return result

def verify(wk,args,rows):
    out=args.out/'verify'
    for name in ['load-objects','link','kvm']:(out/name).mkdir(parents=True,exist_ok=True)
    for name in ['loader','result-codec']:
        target=args.work/name
        if not target.exists():target.symlink_to(args.compiler_tools.resolve()/name)
    keys={}
    for row in rows:
        if not row['ready']:
            row['verdict']=dict(own_body_verdict='not_compiled',compiler_stage=row['stage']);continue
        obj=Path(row['object']).read_bytes();fields=Path(row['fields']).read_bytes()
        key=(hashlib.sha256(obj).hexdigest(),hashlib.sha256(fields).hexdigest())
        if key not in keys:
            index=len(keys)+1;keys[key]=index
            (out/'load-objects'/(str(index)+'.o.gz')).write_bytes(gzip.compress(obj))
            directory=out/'link'/str(index);directory.mkdir(exist_ok=True)
            (directory/'field-authority.tsv.gz').write_bytes(gzip.compress(fields))
        row['load_index']=keys[key]
    wk.GUEST_MEMORY_MB=args.memory_mib
    results=wk.guest(args.work,out,list(keys.values()),'named-source-list',4)if keys else{}
    packed(out/'results.json.gz',results)
    for row in rows:
        if not row['ready']:continue
        value=results[row['load_index']];verdict=dict(function=row['function'])
        wk.apply_verdict(verdict,value,value['verifier_log'],value['libbpf_log']);row['verdict']=verdict
    return rows

def execute(receipt,command):
    command=list(map(str,command));p=subprocess.run(command,capture_output=True,cwd=ROOT)
    packed(receipt,dict(argv=command,rc=p.returncode,stdout=p.stdout.decode(errors='replace'),stderr=p.stderr.decode(errors='replace')))
    p.check_returncode()

def prepare(args,rows):
    offers=[];units=args.work/'entry-units';units.mkdir(exist_ok=True)
    for row in rows:
        if not row['verdict'].get('admitted'):continue
        target=units/(str(row['id'])+'.bc')
        if not target.exists():target.symlink_to(row['terminal'])
        offers.append(dict(id=row['id'],function=row['function'],module=row.get('module',''),
            status='retained',ir_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
            source_btf=str(args.btf),source_authority=row['fields']))
    packed(args.out/'entry-offers.json.gz',offers)
    if not offers:return []
    tools=args.runtime_tools.resolve();compiler=args.compiler_tools.resolve()
    command=[sys.executable,args.runtime_source/'ondemand_prepare.py','--manifest',args.out/'entry-offers.json.gz',
        '--units',units,'--source-btf',args.btf,'--image',args.btf,'--native-set',args.native_set,
        '--source-authority',offers[0]['source_authority'],'--tools',tools,
        '--native-pass',compiler/'types.so','--storage-pass',compiler/'kernel-globals.so',
        '--null-pass',compiler/'null-checks.so','--global-bounds-pass',compiler/'global-bounds.so',
        '--percpu-bounds-pass',compiler/'percpu-bounds.so','--compiled-imports',tools/'compiled-imports',
        '--register-entry',tools/'register-entry-tested','--jobs',str(args.jobs),
        '--discard-intermediates','--work',args.work/'entry','--out',args.out/'entry']
    execute(args.out/'prepare-command.json.gz',command)
    return read(args.out/'entry/functions.json.gz')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['manifest','compiler-tools','runtime-tools','btf','image','native-set','work','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--compiler-source',type=Path,default=ROOT/'experiments/wk-whole-kernel')
    parser.add_argument('--runtime-source',type=Path,default=RT)
    for name in ['native-units','callsite-types','runtime-inputs','scheduler-load','commands','runtime-out']:
        parser.add_argument('--'+name,type=Path)
    parser.add_argument('--jobs',type=int,default=2)
    parser.add_argument('--memory-mib',type=int,default=4096)
    parser.add_argument('--bpf-cpu',default='v4')
    parser.add_argument('--sample-size',type=int,default=0,choices=range(0,17),
                        help='removable entry-count sample; per-call timing remains separate')
    parser.add_argument('--through',choices=['compile','verify','prepare','run'],default='run')
    parser.add_argument('--from-phase',choices=['compile','verify','prepare','run'],default='compile')
    args=parser.parse_args()
    for name,value in vars(args).items():
        if isinstance(value,Path):setattr(args,name,value.resolve())
    for directory in [args.work,args.out]:directory.mkdir(parents=True,exist_ok=True)
    phases=['compile','verify','prepare','run'];first=phases.index(args.from_phase);last=phases.index(args.through)
    if first>last:parser.error('--from-phase follows --through')
    wk=configure(args);rows=read(args.manifest)
    for row in rows:row['source']=str((args.manifest.parent/row['source']).resolve())
    if wk.NATIVE_UNITS:wk.NATIVE_UNITS.names={int(r['id']):r['function']for r in rows}
    packed(args.out/'selection.json.gz',rows)
    if first==0:
        completed=[]
        with ThreadPoolExecutor(max_workers=args.jobs)as pool:
            futures=[pool.submit(compile_one,wk,args,row)for row in rows]
            for future in as_completed(futures):
                row=future.result();completed.append(row);packed(args.out/'compiled.json.gz',completed)
                print(row['function'],row['stage'],flush=True)
        rows=completed
    else:rows=read(args.out/('compiled.json.gz'if first==1 else'verified.json.gz'))
    if first<=1<=last:rows=verify(wk,args,rows);packed(args.out/'verified.json.gz',rows)
    if first<=2<=last:prepared=prepare(args,rows);packed(args.out/'prepared.json.gz',prepared)
    if last==3:
        prepared=read(args.out/'prepared.json.gz')
        if any(r.get('status')=='emitted'for r in prepared):
            if not args.runtime_inputs or not args.scheduler_load:parser.error('runtime needs --runtime-inputs and --scheduler-load')
            runtime_out=args.runtime_out or args.out/'runtime'
            command=[sys.executable,args.runtime_source/'ondemand_run.py','--interface','named',
                '--work',args.work/runtime_out.name,'--out',runtime_out,'--native-image',args.image,
                '--image',args.image,'--snapshot',args.out/'entry/functions.json.gz',
                '--build-inputs',args.runtime_inputs,'--scheduler-load',args.scheduler_load,'--retire-staging']
            if args.commands:command+=['--commands',args.commands]
            if args.sample_size:command+=['--sample-size',str(args.sample_size),'--count-only']
            execute(runtime_out/'source-command.json.gz',command)
        else:packed(args.out/'runtime-skipped.json.gz',dict(reason='no entry emitted; all preparation refusals retained'))
    summary=dict(selected=len(rows),compiled=sum(r['ready']for r in rows),
                 admitted=sum(bool(r.get('verdict',{}).get('admitted'))for r in rows))
    packed(args.out/'summary.json.gz',summary);print(json.dumps(summary),flush=True)

if __name__=='__main__':main()
