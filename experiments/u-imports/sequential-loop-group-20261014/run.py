#!/usr/bin/env python3
"""Paired whole-group comparison; KVM only for changed stock-load artifacts."""
import argparse

def compile():
    import csv,gzip,json,os,subprocess,sys,time
    from pathlib import Path
    from concurrent.futures import ThreadPoolExecutor
    ROOT=Path(__file__).resolve().parents[3];B=ROOT/'.build/u-sequential-loop-group';R=ROOT/'results/u-sequential-loop-group-20261014';identity=json.load(gzip.open(ROOT/'results/wk-20261013T184705Z/identity.json.gz','rt'));P=ROOT/'.build/u-busybox-loop-group/compiler';image=Path(identity['kernel_build'])
    group=json.load(gzip.open(ROOT/'results/u-busybox-loop-group-20261014/group.json.gz','rt'))
    env={k:v for k,v in os.environ.items() if k not in ('EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR')};env.update(EBPFOS_TYPE_BTF=str(image/'vmlinux'),EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf',EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv',P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv')
    def run(n,label,args):
     args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True);d=R/n;d.mkdir(exist_ok=True);(d/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr))
     if p.returncode: raise RuntimeError(label+': '+p.stderr.decode(errors='replace')[-900:])
     return p.stdout.decode()
    def one(r):
     n=r['function'];d=B/n;result=dict(function=n,arms={})
     d.mkdir(exist_ok=True)
     for arm,plugin in [('before',ROOT/'.build/u-busybox-loop-group/after.so'),('after',B/'after.so')]:
      try:
       current=ROOT/'.build/u-busybox-loop-group'/n/'memory-lowering.bc';state=run(n,arm+'-state',[ROOT/'.build/u-busybox-loop-group/controls',current,n])
       for stage,plugins,passes in identity['lowering_stages'][4:]:
        output=d/(arm+'-'+stage+'.bc');run(n,arm+'-'+stage,['opt-18',*['-load-pass-plugin='+str(plugin if p=='loop-counts' else P/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',output]);current=output
       out=d/(arm+'.o');run(n,arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',out])
       run(n,arm+'-fields',[P/'field-tool','--input',current,'--btf',image/'vmlinux','--table',d/(arm+'.scalar'),'--load-table',d/(arm+'.fields'),'--report',d/(arm+'.sites')])
       result['arms'][arm]=dict(compiled=True,object=str(out),fields=str(d/(arm+'.fields')),state=state)
      except Exception as e:result['arms'][arm]=dict(compiled=False,error=str(e))
     print(n,'objects',[(k,v['compiled']) for k,v in result['arms'].items()],flush=True)
     return result
    results=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
     for r in pool.map(one,group):results.append(r);(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(results).encode()))

def scope():
    import gzip,importlib.util,json,sys
    from pathlib import Path
    ROOT=Path(__file__).resolve().parents[3];B=ROOT/'.build/u-sequential-loop-group';R=ROOT/'results/u-sequential-loop-group-20261014';PRIOR=ROOT/'.build/u-busybox-loop-group'
    rows=json.load(gzip.open(R/'objects.json.gz','rt'));changed=[]
    for row in rows:
     n=row['function']
     assert (B/n/'before.o').read_bytes()==(PRIOR/n/'after.o').read_bytes(),n
     assert (B/n/'before.fields').read_bytes()==(PRIOR/n/'after.fields').read_bytes(),n
     if (B/n/'before.o').read_bytes()!=(B/n/'after.o').read_bytes():changed.append(n)
     else:assert (B/n/'before.fields').read_bytes()==(B/n/'after.fields').read_bytes(),n
    (R/'cohort-reuse.json.gz').write_bytes(gzip.compress(json.dumps(dict(group=71,changed=changed,reused=[x['function'] for x in rows if x['function'] not in changed],previous='results/u-busybox-loop-group-20261014',image='533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784')).encode()))
    spec=importlib.util.spec_from_file_location('u_sequential_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.BUILD.mkdir(exist_ok=True);m.RAW=R
    files=[(PRIOR/'loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
    for n in changed:
     for arm in ['before','after']:
      label=n+'-'+arm;d=B/n;files.extend([(d/(arm+'.o'),label+'.o'),(d/(arm+'.fields'),label+'.fields')]);commands.extend(['/loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1'])
    result=m.guest('group-delta',ROOT/'.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage','\n'.join(commands),files)
    for name,data in result.items():(R/('group-delta-'+name+'.gz')).write_bytes(gzip.compress(data))
    print('group',len(rows),'changed',changed,'new receipts',len(result),flush=True)

def fixture():
    import gzip,importlib.util,sys,json,subprocess
    from pathlib import Path
    ROOT=Path(__file__).resolve().parents[3];B=ROOT/'.build/u-sequential-loop-group';R=ROOT/'results/u-sequential-loop-group-20261014'
    spec=importlib.util.spec_from_file_location('u_fixture_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.BUILD.mkdir(exist_ok=True);m.RAW=R
    for arm in ['native','before','after']:
     native=arm=='native';files=[(B/'native' if native else ROOT/'.build/u-private-construction/bpf','execute')]
     if not native:files.append((B/('fixture-'+arm+'.o'),'fixture.o'))
     image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else ROOT/'.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage'
     results=m.guest('fixture-'+arm,image,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n/execute '+('original' if native else '/fixture.o')+' > /output/records 2>&1\necho $? > /output/rc',files)
     for name,data in results.items():(R/('fixture-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
     print(arm,results.get('rc'),results.get('records',b'')[-200:],flush=True)

def report():
    import csv,gzip,json,re,sys,hashlib,subprocess,tarfile
    from pathlib import Path
    ROOT=Path(__file__).resolve().parents[3];B=ROOT/'.build/u-sequential-loop-group';R=ROOT/'results/u-sequential-loop-group-20261014';D=ROOT/'experiments/u-imports/sequential-loop-group-20261014'
    sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
    from run import verifier_failure
    from subprograms import verdicts
    prior={x['function']:x for x in json.load(gzip.open(ROOT/'results/u-busybox-loop-group-20261014/verdicts.json.gz','rt'))};rows=json.load(gzip.open(R/'objects.json.gz','rt'));extract=[];verdict_rows=[]
    for row in rows:
     n=row['function'];d=B/n;changed=(d/'before.o').read_bytes()!=(d/'after.o').read_bytes();result={'function':n}
     for arm in ['before','after']:
      if not changed:result[arm]=prior[n]['after'];continue
      p=R/('group-delta-'+n+'-'+arm+'.json.gz');m=json.load(gzip.open(p,'rt'));v=gzip.open(p.with_name(p.name.replace('.json.gz','.verifier.gz')),'rt').read();checks=verdicts(v,m['rc']!=0,verifier_failure);own=next(c for c in checks if c['function']==n);f,insn=('',None) if m['rc']==0 else verifier_failure(v)
      result[arm]=dict(rc=m['rc'],own=own['verdict'],failure=f,processed=re.findall(r'processed (\d+) insns',v)[-1],checks=checks)

     for arm in ['before','after']:
      if result[arm]['rc']==0:result[arm]['failure']=''
     verdict_rows.append(result);extract.append(dict(kind='original',function=n,before_own=result['before']['own'],after_own=result['after']['own'],new_own=int(result['after']['own']=='admitted' and result['before']['own']!='admitted'),before_rc=result['before']['rc'],after_rc=result['after']['rc'],same_object=int(not changed),same_authority=int((d/'before.fields').read_bytes()==(d/'after.fields').read_bytes()),receipt='new paired KVM load' if changed else 'exact preceding candidate receipts',before_failure=result['before']['failure'],after_failure=result['after']['failure'],processed=result['after'].get('processed','')))
    (R/'verdicts.json.gz').write_bytes(gzip.compress(json.dumps(verdict_rows).encode()))
    assert len(verdict_rows)==71
    print('group',len(rows),'before own',sum(x['before']['own']=='admitted' for x in verdict_rows),'after own',sum(x['after']['own']=='admitted' for x in verdict_rows),'new',sum(x['before']['own']!='admitted' and x['after']['own']=='admitted' for x in verdict_rows))
    a=gzip.open(R/'fixture-native-records.gz','rt').read();c=gzip.open(R/'fixture-after-records.gz','rt').read();assert a==c and a.count('RESULT,')==2048
    for line in a.splitlines():
     if not line.startswith('RESULT,'):continue
     values=line.split(',')[1:];extract.append(dict(kind='differential',case=values[0],passed=1,choose=values[1],value=values[2],result=values[3],prefix=values[4],left=values[5],pointer=values[6],marker=values[7],right=values[8]))
    for line in (B/'sequential-controls-frozen.log').read_text().splitlines():
     if not re.match(r'^\d,\d+,\d$',line):continue
     case,count,passed=line.split(',');extract.append(dict(kind='selection_control',case=case,initializers=count,passed=passed))
    for p in [ROOT/'.build/u-busybox-loop-group/after.so',B/'after.so',ROOT/'tools/componentizer/idioms/finite_memory_loop_iterators.h',ROOT/'tools/componentizer/idioms/test_sequential_loop_iterators.cpp',ROOT/'tests/typed-kernel-memory/sequential_state_entry.c']:
     extract.append(dict(kind='identity',function=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()))
    fields=list(dict.fromkeys(k for row in extract for k in row))
    with (D/'data.csv').open('w',newline='') as f:
     w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(extract)
    assert (D/'data.csv').stat().st_size<1_000_000
    with tarfile.open(R/'selected-products.tar.gz','w:gz',compresslevel=1) as t:
     for row in rows:
      for p in (B/row['function']).iterdir():
       if p.is_file():t.add(p,arcname=row['function']+'/'+p.name)
     for p in [B/'after.so',B/'fixture-source.bc',B/'fixture-before.bc',B/'fixture-after.bc',B/'fixture-before.o',B/'fixture-after.o',B/'native',B/'native.o']:
      t.add(p,arcname=p.name)
     t.add(B/'after-source',arcname='after-source')
    for p in B.glob('*.py'):(R/(p.name+'.gz')).write_bytes(gzip.compress(p.read_bytes()))
    for p in B.glob('*.log'):(R/(p.name+'.gz')).write_bytes(gzip.compress(p.read_bytes()))
    print('CSV',len(extract),(D/'data.csv').stat().st_size,'archive',(R/'selected-products.tar.gz').stat().st_size)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['compile', 'scope', 'fixture', 'report']);args=parser.parse_args();globals()[args.phase]()
