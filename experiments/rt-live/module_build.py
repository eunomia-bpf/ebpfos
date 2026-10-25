#!/usr/bin/env python3
"""Compile one complete source module; never select an admitted subset."""
import argparse,csv,gzip,json,os,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools/eval/whole_image"))
from pipeline import codegen_flags

def read(path):
    data=path.read_bytes()
    return gzip.decompress(data)if path.suffix=='.gz'else data

def build(a):
    a.work.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
    with a.members.open()as stream:rows=[r for r in csv.DictReader(stream)if r['module']==a.module]
    if not rows or len({r['function']for r in rows})!=len(rows):raise ValueError('empty/duplicate module originals')
    names=a.work/'originals';names.write_text(''.join(r['function']+'\n'for r in rows))
    units=a.work/'source-units';units.write_text(''.join(u+'\n'for u in sorted({r['unit']for r in rows})))
    env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.btf),
        EBPFOS_NATIVE_INLINE_IR=str(a.native_inline),EBPFOS_STATIC_CALL_BTF=str(a.source_btf),
        EBPFOS_ASM_FILES_FEATURES=str(a.features),P_X86_TABLE=str(a.source_table))
    commands=[];status=dict(module=a.module,required=len(rows),source_linked=False,
        compiled=False,verified=False,active_together=0,kvm_calls=0)
    def save():
        (a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        (a.out/'status.json.gz').write_bytes(gzip.compress(json.dumps(status).encode()))
    def command(label,args,stage_env=None):
        args=list(map(str,args));q=subprocess.run(args,capture_output=True,env=stage_env)
        record=dict(stage=label,argv=args,rc=q.returncode);commands.append(record)
        (a.out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(record).encode()+b'\n'+q.stdout+q.stderr));save()
        return q
    source=a.work/'module-source.bc'
    scoped=command('source-link',[a.scope_tool,a.source,names,units,source,'--callers',a.caller_source])
    if scoped.returncode:status.update(stopped='source-link');save();return status
    description=json.loads(scoped.stdout);status.update(source_linked=True,
        source_originals=description['source_originals'],source_support=description['source_support'],
        entry_requirements=len(description['entry_requirements']),owned_data=description['owned_data'])
    (a.out/'source-module.json.gz').write_bytes(gzip.compress(scoped.stdout));save()
    # Use the complete matching-image catalog, excluding the whole inside
    # module at once. The smaller image-preparation list is not the runtime
    # boundary, and a per-function list would turn other inside bodies native.
    root=Path(__file__).resolve().parents[2]
    sys.path.insert(0,str(root/'experiments/wk-busybox-open'))
    from scoped import definition
    native_set=a.work/'native-set.def'
    definition(json.loads(read(a.native_catalog)),native_set,
        excluded={r['function']for r in rows}|set(description['support_functions']))
    env['EBPFOS_NATIVE_SET']=str(native_set)
    (a.out/'native-set.def.gz').write_bytes(gzip.compress(native_set.read_bytes()))
    plan=json.loads(read(a.pipeline))
    if not plan or plan[0][0]!='native-boundary':plan.insert(0,['native-boundary',['types'],'ebpfos-native-set,verify'])
    current=source
    for label,plugins,passes in plan:
        output=a.work/(label+'.bc')
        cmd=['opt-18',*['-load-pass-plugin='+str(a.tools/(p+'.so'))for p in plugins],
             '-passes='+passes,current,'-o',output]
        result=command(label,cmd,env)
        if result.returncode:status.update(stopped=label,compiler_returncode=result.returncode);save();return status
        # A per-function boundary list accidentally applied to this unit must
        # never convert another required original into a native declaration.
        complete=command(label+'-originals',[a.scope_tool,'--inspect',output,names,units,'-'])
        if complete.returncode:status.update(stopped=label+'-originals');save();return status
        current=output
    result=command('codegen',['llc-18',*codegen_flags(getattr(a,"bpf_cpu","v4")),current,'-o',a.work/'module.o'])
    status.update(compiled=result.returncode==0,stopped='codegen'if result.returncode else'compiled-not-admitted')
    save();return status

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['source','caller-source','members','scope-tool','pipeline','tools','native-catalog',
                 'native-inline','btf','source-btf','features','source-table','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument("--bpf-cpu",choices=("v3","v4"),default="v4")
    p.add_argument('--module',required=True)
    a=p.parse_args()
    for name,value in vars(a).items():
        if isinstance(value,Path):setattr(a,name,value.resolve())
    status=build(a)
    print(json.dumps(status),flush=True)
    return 0 if status['compiled'] else 1
if __name__=='__main__':sys.exit(main())
