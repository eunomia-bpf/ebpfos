import csv,gzip,json,os,subprocess,sys,hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-loop-regressions-20261014';R=ROOT/'results/u-loop-regressions-20261014';W=ROOT/'results/wk-20261013T221458Z';P=ROOT/'.build/wk-whole-kernel/20261013T221458Z';identity=json.load(gzip.open(W/'identity.json.gz','rt'))
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from reachability import Reachability
inv=list(csv.DictReader(gzip.open(W/'functions.tsv.gz','rt'),delimiter='\t'));graph={x['function']:x for x in inv};reach=Reachability(graph)
source=B/'prepared.bc'
if not source.exists():
 digest=json.load(gzip.open(W/'prepared-image.json.gz','rt'))['sha256'];source.write_bytes(gzip.decompress((ROOT/'results/wk-cache/blobs'/digest[:2]/(digest+'.gz')).read_bytes()))
assert hashlib.sha256(source.read_bytes()).hexdigest()==json.load(gzip.open(W/'prepared-image.json.gz','rt'))['sha256']
group=[x for x in csv.DictReader(open(ROOT/'docs/history/wk-runs/wk-20261013T221458Z-losses-01.csv')) if x['owner']=='U'];assert len(group)==16
controls=['is_free_buddy_page','set_ps_flags','parse_header','array_map_meta_equal','power_supply_batinfo_ocv2cap']
(R/'group.json.gz').write_bytes(gzip.compress(json.dumps(dict(regressions=group,controls=controls)).encode()))
env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']};env.update(EBPFOS_TYPE_BTF=identity['kernel_build']+'/vmlinux',EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf',P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv',EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv')
def run(n,label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True,env=env);d=R/n;d.mkdir(exist_ok=True);(d/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stderr.decode(errors='replace')
def one(n):
 d=B/n;d.mkdir(exist_ok=True);members,ext,indirect=reach(n); result=dict(function=n,external=sorted(ext),indirect=indirect,members=sorted(members) if not(ext or indirect) else [n],arms={})
 try:
  if ext or indirect:
   run(n,'extract',[P/'units','--input',source,'--out',d,'--select-function='+n]);(d/(str(graph[n]['id'])+'.bc')).rename(d/'source.bc')
  else:
   (d/'members').write_text('\n'.join(sorted(members))+'\n');run(n,'source',[P/'linker','--input',source,'--members',d/'members','--entry',n,'--out',d/'source.bc','--graph',d/'graph.tsv'])
  run(n,'driver',[P/'driver','--input',d/'source.bc','--entry',n,'--btf',Path(identity['kernel_build'])/'vmlinux','--out',d/'driver.bc'])
  current=d/'driver.bc'
  for stage,plugins,passes in identity['lowering_stages'][:4]:
   output=d/(stage+'.bc');run(n,stage,['opt-18',*['-load-pass-plugin='+str(P/(x+'.so')) for x in plugins],'-passes='+passes,current,'-o',output]);current=output
  prefix=current
  for arm,loop in [('before',ROOT/'.build/u-sequential-loop-group/after.so'),('after',B/'after.so')]:
   current=prefix
   for stage,plugins,passes in identity['lowering_stages'][4:]:
    output=d/(arm+'-'+stage+'.bc');diagnostic=run(n,arm+'-'+stage,['opt-18',*['-load-pass-plugin='+str(loop if x=='loop-counts' else P/(x+'.so')) for x in plugins],'-passes='+passes,current,'-o',output]);current=output
    if stage=='refine':result['arms'][arm]={'lowered': 'bounded_loop_callback '+n+' ' in diagnostic or 'finite_memory_loop_iterator '+n+' ' in diagnostic}
   run(n,arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',d/(arm+'.o')]);run(n,arm+'-fields',[P/'field-tool','--input',current,'--btf',Path(identity['kernel_build'])/'vmlinux','--table',d/(arm+'.scalar'),'--load-table',d/(arm+'.fields'),'--report',d/(arm+'.sites')]);result['arms'][arm]['compiled']=True
 except subprocess.CalledProcessError as e:result['error']=str(e)
 print(n,[(a,v) for a,v in result['arms'].items()],result.get('error',''),flush=True);return result
rows=[]
with ThreadPoolExecutor(max_workers=2) as pool:
 for x in pool.map(one,[x['function'] for x in group]+controls):
  rows.append(x);(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
(R/'identity.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode()))
