#!/usr/bin/env python3
"""Four actual CORE bodies; no whole-image compilation or execution."""
import argparse,csv,gzip,importlib.util,json,subprocess,tarfile
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file()); HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('wk_transport',ROOT/'experiments/wk-whole-kernel/run.py')
wk=importlib.util.module_from_spec(spec);spec.loader.exec_module(wk)
NAMES=['xas_find_marked','hrtimer_active','pgdat_balanced','__zone_watermark_ok']

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,required=True)
    p.add_argument('--resume',action='store_true')
    p.add_argument('--wk-run',type=Path,help='Completed WK report; otherwise reuse the published historical cohort CSVs')
    a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=a.resume);work=out/'work';work.mkdir(exist_ok=a.resume);compiler=a.compiler.resolve()
    if not (work/'core-names').exists():
        from snapshot import snapshot
        snapshot(out,a.wk_run)
    def invoke(argv,name):
        rc,raw=wk.invoke(argv,out/(name+'.gz'),timeout=600)
        if rc:raise RuntimeError(name+': '+raw[-2000:])
        return raw
    for name in ['run.py','cuts.cpp','boundaries.cpp','extract.py','names.cpp','snapshot.py']:
        target=out/(name+'.gz')
        if target.exists():target=out/(name+'.final.gz')
        wk.packed(target,(HERE/name).read_bytes())
    invoke(['clang-18','--version'],'compiler')
    for name in ['cuts','boundaries','names']:
        if a.resume and (work/name).exists():continue
        invoke(['clang++-18','-O2',*wk.flags('core irreader bitwriter transformutils analysis scalaropts'),'-std=c++17',HERE/(name+'.cpp'),'-o',work/name],name+'-build')
    # Read names from this exact prepared image; original-image IDs differ.
    inventory=invoke([work/'names',compiler/'prepared/linked.bc'],'lazy-names')
    selected=[r for r in csv.DictReader(inventory.splitlines(),delimiter='\t') if r['function'] in NAMES]
    if {r['function'] for r in selected} != set(NAMES):raise RuntimeError('selected names missing')
    invoke([compiler/'units','--input',compiler/'prepared/linked.bc','--out',work/'units','--select',','.join(r['id'] for r in selected)],'extraction')
    rows=[];ids=[]
    for r in selected:
        source=work/'units'/(r['id']+'.bc');name=r['function']
        invoke([work/'boundaries',source],name+'-source-boundaries')
        base=work/name;base.mkdir()
        stage,msg,obj=wk.lower(compiler,source,base,out/'compile'/name)
        if obj is None:raise RuntimeError(name+' compile '+stage+': '+msg[-2000:])
        for variant in ['original','cuts']:
            folder=work/(name+'-'+variant);folder.mkdir();typed=base/'types.bc'
            if variant=='cuts':
                invoke([work/'cuts',typed,name,folder/'cuts.bc'],name+'-cuts')
                typed=folder/'cuts.bc'
            invoke([work/'boundaries',typed],name+'-'+variant+'-lowered-boundaries')
            invoke(['llvm-dis-18',typed,'-o','-'],name+'-'+variant+'-ir')
            invoke([compiler/'driver','--input',typed,'--entry',name,'--btf',wk.CANONICAL/'vmlinux.btf','--out',folder/'driver.bc'],name+'-'+variant+'-driver')
            invoke(['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',folder/'driver.bc','-o',folder/'load.o'],name+'-'+variant+'-codegen')
            invoke(['llvm-objdump-18','-dr',folder/'load.o'],name+'-'+variant+'-disassembly')
            invoke(['llvm-readobj-18','--stack-sizes',folder/'load.o'],name+'-'+variant+'-stack')
            index=len(rows);ids.append(index)
            wk.packed(out/'load-objects'/(str(index)+'.o.gz'),(folder/'load.o').read_bytes())
            rows.append(dict(id=index,function=name,variant=variant,body_slots=wk.instruction_count(folder/'load.o',name)))
    (work/'loader').symlink_to(compiler/'loader');wk.packed(out/'loader.gz',(compiler/'loader').read_bytes())
    (out/'kvm').mkdir();measured=wk.guest(work,out,ids,'core-loop-cuts',1)
    for row in rows:
        value=measured[row['id']];value.pop('verifier_log');value.pop('libbpf_log');row.update(value)
    wk.packed(out/'rows.json.gz',json.dumps(rows,indent=2).encode())
    with tarfile.open(out/'derived-work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
    print(json.dumps(rows,indent=2))

if __name__=='__main__':main()
