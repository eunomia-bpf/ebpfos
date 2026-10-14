from pathlib import Path
import gzip,json,os,subprocess,hashlib
from concurrent.futures import ThreadPoolExecutor
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-native-trust-contracts-20261014';R=ROOT/'results/u-native-trust-contracts-20261014';OLD=ROOT/'results/wk-busybox-open-scope-20261014';C=Path('/workspaces/canonical/20261006-2d3e88d9f');IMAGE=ROOT/'.build/p-busybox-open-20261014/image';WK=ROOT/'.build/wk-busybox-open-scope-20261014';CACHE=ROOT/'results/wk-cache'
identity=json.load(gzip.open(OLD/'identity.json.gz','rt'));selected=json.load(gzip.open(R/'selection.json.gz','rt'));objects=json.load(gzip.open(OLD/'verdict-cache-inputs.json.gz','rt'))['objects'];prefixes=json.load(gzip.open(R/'prefixes.json.gz','rt'))
env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']};env.update(EBPFOS_STATIC_CALL_BTF=str(C/'vmlinux.btf'),EBPFOS_TYPE_BTF=str(IMAGE/'vmlinux'),EBPFOS_ASM_FILES_FEATURES=str(C/'feature-bits.tsv'),P_X86_TABLE=str(C/'p-source-table.tsv'))
def run(n,label,args):
 args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True);d=R/n;d.mkdir(exist_ok=True);(d/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return (p.stdout+p.stderr).decode(errors='replace')
def one(x):
 n=x['function'];d=B/str(x['id']);out=dict(function=n,id=x['id'],arms={})
 for arm in ['before','after']:
  try:
   current=d/'refine.bc'
   if prefixes[str(x['id'])].get('standalone'):
    # The unchanged standalone route is checked separately at the original
    # source unit below; do not reinterpret generated tags as source tags.
    probe=d/(arm+'-source-probe.bc')
    log=run(n,arm+'-source-probe',['opt-18','-load-pass-plugin='+str(B/(arm+'.so')),'-passes=ebpfos-btf-object-types,verify',d/'native.bc','-o',probe])
    if arm=='after':assert '"forwarded_trusted_arguments":0' in log,log
    stages=[];out['arms'][arm]={'types_log':log}
   else:stages=identity['lowering_stages'][5:]
   for stage,plugins,passes in stages:
    target=d/(arm+'-'+stage+'.bc');log=run(n,arm+'-'+stage,['opt-18',*['-load-pass-plugin='+str(B/(arm+'.so') if p=='types' else B/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',target]);current=target
    if stage=='types':out['arms'][arm]={'types_log':log}
   obj=d/(arm+'.o');run(n,arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',obj]);out['arms'][arm]['original_load_object_equal']=hashlib.sha256(obj.read_bytes()).hexdigest()==objects[str(x['id'])]
   run(n,arm+'-fields',[WK/'field-tool','--input',current,'--btf',IMAGE/'vmlinux','--table',d/(arm+'.scalar'),'--load-table',d/(arm+'.fields'),'--report',d/(arm+'.sites')]);out['arms'][arm]['compiled']=True
  except subprocess.CalledProcessError as e:out['arms'].setdefault(arm,{})['error']=str(e.cmd[:2]);out['arms'][arm]['compiled']=False
 print(n,[(a,v['compiled'],v.get('original_load_object_equal')) for a,v in out['arms'].items()],flush=True);return out
rows=[]
with ThreadPoolExecutor(max_workers=2) as pool:
 for x in pool.map(one,selected):rows.append(x);(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
(R/'identity.json.gz').write_bytes(gzip.compress(json.dumps(dict(source=identity,prefixes=prefixes,comparison_plugins={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in B.glob('*.so')},group=len(selected),image=str(IMAGE))).encode()))
