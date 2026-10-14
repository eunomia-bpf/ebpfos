#!/usr/bin/env python3
"""Scoped paired checks of U’s complete 71-function BusyBox loop group."""
import argparse

def prepare():
    import csv,gzip,json,os,subprocess,sys,hashlib
    from pathlib import Path
    from concurrent.futures import ThreadPoolExecutor
    ROOT=Path(__file__).resolve().parents[3]; B=ROOT/'.build/u-busybox-loop-group'; R=ROOT/'results/u-busybox-loop-group-20261014'; W=ROOT/'results/wk-20261013T184705Z'
    sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
    from reachability import Reachability
    identity=json.load(gzip.open(W/'identity.json.gz','rt'))
    P=B/'compiler';P.mkdir(exist_ok=True)
    for p in (W/'compiler').iterdir():
     q=P/p.stem
     if not q.exists():q.write_bytes(gzip.decompress(p.read_bytes()));q.chmod(0o755)
    source=B/'prepared.bc'
    if not source.exists():
     d=json.load(gzip.open(W/'prepared-image.json.gz','rt'))['sha256'];source.write_bytes(gzip.decompress((ROOT/'results/wk-cache/blobs'/d[:2]/(d+'.gz')).read_bytes()))
    assert hashlib.file_digest(source.open('rb'),'sha256').hexdigest()==json.load(gzip.open(W/'prepared-image.json.gz','rt'))['sha256']
    inv=list(csv.DictReader(gzip.open(W/'functions.tsv.gz','rt'),delimiter='\t'));graph={r['function']:r for r in inv}; reach=Reachability(graph)
    group=[r for r in csv.DictReader(open(ROOT/'docs/history/wk-runs/wk-20261013T184705Z-busybox-worklist/functions-01.csv')) if r['greedy_80']=='1' and r['owner']=='U' and r['cause'].startswith('loop_bound:')]
    (R/'group.json.gz').write_bytes(gzip.compress(json.dumps(group).encode()))
    image=Path(identity['kernel_build']);env={k:v for k,v in os.environ.items() if k not in ('EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR')};env.update(EBPFOS_TYPE_BTF=str(image/'vmlinux'),EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf',EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv',P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv')
    def run(n,label,args):
     p=subprocess.run(list(map(str,args)),env=env,capture_output=True);d=R/n;d.mkdir(exist_ok=True);(d/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,args)),rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr))
     if p.returncode:raise RuntimeError(n+' '+label+' '+p.stderr.decode(errors='replace')[-500:])
     return p.stdout.decode()
    def one(r):
     n=r['function'];d=B/n;d.mkdir(exist_ok=True); members,ext,indirect=reach(n)
     # Preserve open edges on the actual root's extraction. Never build its huge unresolved closure.
     if ext or indirect:
      text=run(n,'extract',[P/'units','--input',source,'--out',d,'--select-function='+n]);q=d/(str(graph[n]['id'])+'.bc');q.rename(d/'source.bc')
     else:
      (d/'members').write_text('\n'.join(sorted(members))+'\n');run(n,'link',[P/'linker','--input',source,'--members',d/'members','--entry',n,'--out',d/'source.bc','--graph',d/'graph.tsv'])
     run(n,'driver',[P/'driver','--input',d/'source.bc','--entry',n,'--btf',image/'vmlinux','--out',d/'driver.bc'])
     current=d/'driver.bc'
     for stage,plugins,passes in identity['lowering_stages'][:4]:
      out=d/(stage+'.bc');run(n,stage,['opt-18',*['-load-pass-plugin='+str(P/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',out]);current=out
     run(n,'state',[ROOT/'.build/u-numeric-effect-loops/controls',current,n])
     print(n,'prefix ready',len(members),'open',len(ext),indirect,flush=True)
     return dict(function=n,members=sorted(members) if not(ext or indirect) else [n],external=sorted(ext),indirect=indirect,prefix=str(current))
    results=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
     for r in pool.map(one,group):results.append(r);(R/'prefixes.json.gz').write_bytes(gzip.compress(json.dumps(results).encode()))
    (R/'identity.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode()))

def compile():
    import csv,gzip,json,os,subprocess,sys,time
    from pathlib import Path
    from concurrent.futures import ThreadPoolExecutor
    ROOT=Path(__file__).resolve().parents[3];B=ROOT/'.build/u-busybox-loop-group';R=ROOT/'results/u-busybox-loop-group-20261014';identity=json.load(gzip.open(ROOT/'results/wk-20261013T184705Z/identity.json.gz','rt'));P=B/'compiler';image=Path(identity['kernel_build'])
    group=json.load(gzip.open(R/'group.json.gz','rt'))
    env={k:v for k,v in os.environ.items() if k not in ('EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR')};env.update(EBPFOS_TYPE_BTF=str(image/'vmlinux'),EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf',EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv',P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv')
    def run(n,label,args):
     args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True);d=R/n;d.mkdir(exist_ok=True);(d/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr))
     if p.returncode: raise RuntimeError(label+': '+p.stderr.decode(errors='replace')[-900:])
     return p.stdout.decode()
    def one(r):
     n=r['function'];d=B/n;result=dict(function=n,arms={})
     while not (R/n/'state.gz').exists():time.sleep(.25)
     for arm,plugin in [('before',ROOT/'.build/u-numeric-effect-loops/loop-counts.so'),('after',B/'after.so')]:
      try:
       current=d/'memory-lowering.bc';state=run(n,arm+'-state',[B/'controls',current,n])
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
    import gzip,importlib.util,json,sys,time,shlex
    from pathlib import Path
    ROOT=Path(__file__).resolve().parents[3];B=ROOT/'.build/u-busybox-loop-group';R=ROOT/'results/u-busybox-loop-group-20261014'
    spec=importlib.util.spec_from_file_location('u_loop_group_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.BUILD.mkdir(exist_ok=True);m.RAW=R
    group=json.load(gzip.open(R/'group.json.gz','rt'));image=ROOT/'.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage'
    for chunk,base in enumerate(range(0,len(group),18)):
     names=[r['function'] for r in group[base:base+18]]
     while True:
      rows=json.load(gzip.open(R/'objects.json.gz','rt')) if (R/'objects.json.gz').exists() else []
      byname={r['function']:r for r in rows}
      if set(names)<=set(byname):break
      time.sleep(.5)
     files=[(B/'loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
     for name in names:
      for arm in ['before','after']:
       entry=byname[name]['arms'][arm]
       if not entry['compiled']:continue
       label=name+'-'+arm;files.extend([(Path(entry['object']),label+'.o'),(Path(entry['fields']),label+'.fields')])
       commands.extend(['echo BEGIN '+shlex.quote(label),'/bin/busybox timeout -s 9 60 /loader /'+shlex.quote(label+'.o')+' /output/'+shlex.quote(label)+' /'+shlex.quote(label+'.fields')+' > /output/'+shlex.quote(label+'.load.log')+' 2>&1','echo END '+shlex.quote(label)+' $?'])
     label='group-'+str(chunk);result=m.guest(label,image,'\n'.join(commands),files)
     for name,data in result.items():(R/(label+'-'+name+'.gz')).write_bytes(gzip.compress(data))
     print(label,'complete',len(names),'roots',len(result),'raw records',flush=True)

def fixture():
    import gzip,importlib.util,sys,json,subprocess
    from pathlib import Path
    ROOT=Path(__file__).resolve().parents[3];B=ROOT/'.build/u-busybox-loop-group';R=ROOT/'results/u-busybox-loop-group-20261014'
    spec=importlib.util.spec_from_file_location('u_fixture_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.BUILD.mkdir(exist_ok=True);m.RAW=R
    for arm in ['native','before','after']:
     native=arm=='native';files=[(B/'native' if native else ROOT/'.build/u-private-construction/bpf','execute')]
     if not native:files.append((B/('fixture-'+arm+'.o'),'fixture.o'))
     image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else ROOT/'.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage'
     results=m.guest('fixture-'+arm,image,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n/execute '+('original' if native else '/fixture.o')+' > /output/records 2>&1\necho $? > /output/rc',files)
     for name,data in results.items():(R/('fixture-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
     print(arm,results.get('rc'),results.get('records',b'')[-200:],flush=True)

def compact():
    import gzip,importlib.util,sys,shlex
    from pathlib import Path
    ROOT=Path(__file__).resolve().parents[3];B=ROOT/'.build/u-busybox-loop-group';R=ROOT/'results/u-busybox-loop-group-20261014'
    spec=importlib.util.spec_from_file_location('u_compact_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.BUILD.mkdir(exist_ok=True);m.RAW=R
    files=[(ROOT/'.build/u-numeric-effect-loops/quiet-loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
    for n,d in [('pcpu_chunk_refresh_hint',B/'pcpu_chunk_refresh_hint'),('pcpu_next_md_free_region',ROOT/'.build/u-numeric-effect-loops/pcpu_next_md_free_region')]:
     for arm in ['before','after']:
      label=n+'-'+arm;files.extend([(d/(arm+'.o'),label+'.o'),(d/(arm+'.fields'),label+'.fields')]);commands.extend(['echo BEGIN '+label,'/bin/busybox timeout -s 9 110 /loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1','echo END '+label+' $?'])
    results=m.guest('compact',ROOT/'.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage','\n'.join(commands),files)
    for name,data in results.items():(R/('compact-'+name+'.gz')).write_bytes(gzip.compress(data))
    print('compact complete',len(results),flush=True)

def retry_verbose():
    import gzip,importlib.util,sys
    from pathlib import Path
    ROOT=Path(__file__).resolve().parents[3];B=ROOT/'.build/u-busybox-loop-group';R=ROOT/'results/u-busybox-loop-group-20261014'
    spec=importlib.util.spec_from_file_location('u_verbose_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.BUILD.mkdir(exist_ok=True);m.RAW=R
    n='pcpu_chunk_refresh_hint';d=B/n
    files=[(B/'loader','loader'),(d/'after.o','caller.o'),(d/'after.fields','caller.fields')]
    results=m.guest('retry-verbose',ROOT/'.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage','/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n/bin/busybox timeout -s 9 240 /loader /caller.o /output/caller /caller.fields > /output/caller.load.log 2>&1\necho $? > /output/rc',files)
    for name,data in results.items():(R/('retry-verbose-'+name+'.gz')).write_bytes(gzip.compress(data))
    print('retry complete',results.get('rc'),flush=True)

def readback():
    import csv,gzip,json,re,sys
    from pathlib import Path
    ROOT=Path(__file__).resolve().parents[3];B=ROOT/'.build/u-busybox-loop-group';R=ROOT/'results/u-busybox-loop-group-20261014'
    sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
    from run import verifier_failure,classify
    from subprograms import verdicts
    rows=[]
    for r in json.load(gzip.open(R/'objects.json.gz','rt')):
     out={'function':r['function']}
     for arm in ['before','after']:
      prefix=r['function']+'-'+arm;p=next(R.glob('group-*-'+prefix+'.json.gz'),None)
      if not p and r['function']=='pcpu_chunk_refresh_hint':
       assert (B/r['function']/'before.o').read_bytes()==(B/r['function']/'after.o').read_bytes()
       assert (B/r['function']/'before.fields').read_bytes()==(B/r['function']/'after.fields').read_bytes()
       p=next(R.glob('retry-verbose-caller*.json.gz'))
      if not p:out[arm]={'compiled':r['arms'][arm]['compiled'],'checked':False};continue
      measured=json.load(gzip.open(p,'rt'));v=gzip.open(p.with_name(p.name.replace('.json.gz','.verifier.gz')),'rt').read();lib=gzip.open(p.with_name('retry-verbose-caller.load.log.gz' if p.name.startswith('retry-verbose') else p.name.replace('.json.gz','.load.log.gz')),'rt').read()
      checks=verdicts(v,measured['rc']!=0,verifier_failure);own=next((c for c in checks if c['function']==r['function']),None)
      failure,insn=('',None) if measured['rc']==0 else verifier_failure(v or lib)
      out[arm]=dict(compiled=True,checked=True,rc=measured['rc'],log_full=measured['verifier_log_full'],own=own['verdict'] if own else 'not_checked',failure=failure,cause=classify(failure),checks=checks)
      out[arm]['own_failure']=own.get('message','') if own else ''
     rows.append(out)
    (R/'verdicts.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
    checked=[r for r in rows if r['after'].get('checked') and r['before'].get('checked')]
    print('paired loads',len(checked),'before own',sum(r['before']['own']=='admitted' for r in checked),'after own',sum(r['after']['own']=='admitted' for r in checked),'new',sum(r['after']['own']=='admitted' and r['before']['own']!='admitted' for r in checked))
    for r in checked:
     if r['after']['own']=='admitted' or r['after']['own']!=r['before']['own'] or r['after']['failure']!=r['before']['failure']:
      print(r['function'],[(a,r[a]['rc'],r[a]['own'],r[a]['own_failure'] or r[a]['failure']) for a in ['before','after']])

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['prepare', 'compile', 'scope', 'fixture', 'compact', 'retry_verbose', 'readback']);args=parser.parse_args();globals()[args.phase]()
