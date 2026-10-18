#!/usr/bin/env python3
"""Diagnose final-interface preservation with the same retained compiler tools."""
from pathlib import Path
import argparse,csv,ctypes,gzip,hashlib,importlib.util,json,os,re,shutil,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
CURRENT=ROOT/'results/wk-open-image-20261018T032107Z'
BUILD=ROOT/'.build/wk-published-contract-replay-current'
STATE=ROOT/'.build/wk-whole-kernel/published-contract-replay-current.json'
FUNCTIONS=['activate_task','task_rq_unlock','enqueue_task','dequeue_task','deactivate_task','switching_from_fair','__cond_resched_lock','nr_running']

def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))

def pack(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    data=value if isinstance(value,bytes) else json.dumps(value,sort_keys=True).encode()
    path.write_bytes(gzip.compress(data,mtime=0))

def table(name,rows):
    with(HERE/(name+'.csv')).open('w')as f:
        writer=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    assert(HERE/(name+'.csv')).stat().st_size<=1000000

def command(raw,label,argv,env=None):
    argv=list(map(str,argv))
    result=subprocess.run(argv,capture_output=True,env=env)
    pack(raw/(label+'.json.gz'),json.dumps(dict(argv=argv,rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr)
    result.check_returncode()
    return result.stdout

def contract_reader():
    path=HERE.parent/'caller-input-replay/contract_readback.py'
    spec=importlib.util.spec_from_file_location('retained_contract_reader',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.BTF

def prepare():
    from datetime import datetime,timezone
    assert not BUILD.exists()and not STATE.exists(),'preserve the actual attempt'
    state=json.loads((ROOT/'.build/wk-whole-kernel/open-image-current.json').read_text())
    active=Path(state['build']);assert state['raw']==str(CURRENT.relative_to(ROOT))
    raw=ROOT/'results'/('wk-published-contract-replay-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    raw.mkdir();BUILD.mkdir()
    state=dict(raw=str(raw),build=str(BUILD),borrowed_tools=str(active),source_run=str(CURRENT),phase='host preparation; no KVM result')
    STATE.write_text(json.dumps(state))
    for name in ['driver','bpf-codegen','loader','result-codec']:(BUILD/name).symlink_to(active/name)
    sys.path.insert(0,str(active/'sources/e98bb0237fc343adeb66ee1a3af148ac85b7f790/experiments/wk-whole-kernel'))
    import run as runner
    identity=read(CURRENT/'identity.json.gz');env=dict(os.environ,EBPFOS_TYPE_BTF=str(Path(identity['kernel_build'])/'vmlinux'))
    publication=read(CURRENT/'stream-publication.json.gz');sources={}
    for batch in range(publication['batch']+1):
        arm=CURRENT/'batches'/f'{batch:04d}'
        for row in(json.loads(line)for line in gzip.open(arm/'per-function.jsonl.gz','rt')):
            if row['function']in FUNCTIONS:sources[row['function']]=(row,batch)
    assert set(sources)==set(FUNCTIONS)
    table('candidates',[dict(function=n,source_id=sources[n][0]['id'],batch=sources[n][1],compiled=int(sources[n][0]['compiled']),current_own_verdict=sources[n][0]['own_body_verdict'])for n in FUNCTIONS])
    (HERE/'analysis.md').write_text(f'''# Published-interface replay: preparation

Raw:`{raw.relative_to(ROOT)}/`. Eight already-compiled scheduler originals,including the five gained admissions,task_rq_unlock loss and two stable controls,are prepared with the same frozen e98bb compiler tools. Both arms use each exact final lowered unit. The diagnostic prediction arm omits --published-contracts;the authoritative arm preserves the source-published interface. Original bodies and real helpers remain. This is load-only;it executes no kernel function or application,adds no linked credit,and establishes no all-eBPF closure.

The same runtime358 image,4 CPUs/4GiB and unchanged limits are used. No canonical IR/BTF/image copy,new source-lowering compile,verifier rule,JIT change or budget increase. This test may reproduce a weaker diagnostic contract but will not apply it as a fix or turn its admission into a published-source result. Actual host BTF graph/tag comparisons and body diffs are extracted next;KVM verdicts stay pending.\n''')
    BTF=contract_reader();controls=[]
    for number,name in enumerate(FUNCTIONS):
        row,batch=sources[name];index=row['id'];folder=BUILD/str(index);folder.mkdir()
        unit=folder/'source.bc';unit.write_bytes(gzip.decompress((CURRENT/'units'/f'{index}.bc.gz').read_bytes()))
        pack(raw/'derived'/f'{index}-source.bc.gz',unit.read_bytes())
        source_object=folder/'source.o';source_object.write_bytes(gzip.decompress((CURRENT/'objects'/f'{index}.o.gz').read_bytes()))
        pack(raw/'derived'/f'{index}-source.o.gz',source_object.read_bytes())
        original=BTF(source_object);source_graphs=original.functions();original.close()
        text=command(raw,f'host/{index}-disassemble',['llvm-dis-18',unit,'-o','-']).decode()
        definitions=re.findall(r'^define .*?@([^ (]+)\(',text,re.M)
        for arm,extra in [('prediction',[]),('published',['--published-contracts'])]:
            load_id=2*number+(arm=='published');derived=folder/(arm+'.bc');obj=folder/(arm+'.o')
            command(raw,f'host/{index}-{arm}-driver',[BUILD/'driver','--input',unit,'--entry',name,'--btf',runner.CANONICAL/'vmlinux.btf','--out',derived,*extra],env)
            command(raw,f'host/{index}-{arm}-body-diff',['llvm-diff-18',unit,derived,*definitions])
            command(raw,f'host/{index}-{arm}-codegen',[BUILD/'bpf-codegen',*runner.codegen_flags(),derived,'-o',obj])
            output=BTF(obj);graphs=output.functions();output.close()
            changed=[n for n,shape in source_graphs.items()if graphs.get(n)!=shape]
            assert arm!='published'or not changed,(name,changed)
            pack(raw/'derived'/f'{index}-{arm}.bc.gz',derived.read_bytes())
            pack(raw/'load-objects'/f'{load_id}.o.gz',obj.read_bytes())
            authority=CURRENT/'batches'/f'{batch:04d}'/'link'/str(index)/'field-authority.tsv.gz'
            target=raw/'link'/str(load_id)/'field-authority.tsv.gz';target.parent.mkdir(parents=True);target.write_bytes(authority.read_bytes())
            controls.append(dict(function=name,source_id=index,load_id=load_id,arm=arm,original_definitions_unchanged=len(definitions),emitted_source_prototypes=len(source_graphs),changed_source_prototypes=len(changed),changed_functions=';'.join(changed),interfaces_match_published_source=not changed,object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest()))
    table('host-controls',controls)
    with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
        for name in ['driver','bpf-codegen','loader','result-codec']:z.write(BUILD/name,'tools/'+name)
        for p in HERE.glob('*.py'):z.write(p,'readers/'+p.name)
        z.write(HERE.parent/'caller-input-replay/contract_readback.py','readers/contract_readback.py')
    (raw/'field-authority.tsv.gz').write_bytes((CURRENT/'field-authority.tsv.gz').read_bytes())
    state['phase']='16 object preparations complete; original bodies unchanged; KVM pending';STATE.write_text(json.dumps(state))
    print(json.dumps(state),flush=True)

def verify():
    state=json.loads(STATE.read_text());raw=Path(state['raw']);active=Path(state['borrowed_tools'])
    sys.path.insert(0,str(active/'sources/e98bb0237fc343adeb66ee1a3af148ac85b7f790/experiments/wk-whole-kernel'))
    import run as runner
    from cache import Cache
    identity=read(CURRENT/'identity.json.gz');runner.KERNEL_BUILD=Path(identity['kernel_build']);runner.BPF_CPU='v4';runner.CACHE=Cache(ROOT/'results/wk-cache',raw);runner.CACHE.context=identity['input']
    metadata=list(csv.DictReader((HERE/'host-controls.csv').open()));rows={int(r['load_id']):dict(id=int(r['load_id']),function=r['function'],compiled=True,compiler_stage='compiled',admitted=False,own_body_verdict='not_checked',verification='ready',arm=r['arm'],source_id=int(r['source_id']))for r in metadata}
    try:
        runner.verify_all(BUILD,raw,list(rows),rows,1,32)
        pack(raw/'per-function.jsonl.gz',b''.join(json.dumps(r,sort_keys=True).encode()+b'\n'for r in rows.values()))
    finally:runner.CACHE.close(False)
    state['phase']='paired load receipts complete; report pending';STATE.write_text(json.dumps(state));print(json.dumps(state),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--prepare',action='store_true');parser.add_argument('--verify',action='store_true');args=parser.parse_args()
    if args.prepare:prepare()
    elif args.verify:verify()
    else:parser.error('choose a step')
