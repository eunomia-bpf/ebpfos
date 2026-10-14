from pathlib import Path
import gzip,json,subprocess,os,hashlib
from concurrent.futures import ThreadPoolExecutor
ROOT=Path('/workspaces/repository');OLD=ROOT/'.build/u-native-trust-contracts-20261014';B=ROOT/'.build/u-nullable-trusted-forwarders-20261014';R=ROOT/'results/u-nullable-trusted-forwarders-20261014';IMAGE=ROOT/'.build/p-busybox-open-20261014/image';WK=ROOT/'.build/wk-busybox-open-scope-20261014'
selection=json.load(gzip.open(ROOT/'results/u-native-trust-contracts-20261014/selection.json.gz','rt'));prefix=json.load(gzip.open(ROOT/'results/u-native-trust-contracts-20261014/prefixes.json.gz','rt'));identity=json.load(gzip.open(ROOT/'results/wk-busybox-open-scope-20261014/identity.json.gz','rt'))
env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']};env['EBPFOS_TYPE_BTF']=str(IMAGE/'vmlinux')
def run(name,label,args):
 d=R/name;d.mkdir(exist_ok=True);args=list(map(str,args));p=subprocess.run(args,capture_output=True,env=env);(d/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
def one(x):
 name=x['function'];old=OLD/str(x['id']);d=B/str(x['id']);d.mkdir(exist_ok=True);current=old/'refine.bc'
 for stage,plugins,passes in ([] if prefix[str(x['id'])].get('standalone') else identity['lowering_stages'][5:]):
  target=d/(stage+'.bc');run(name,stage,['opt-18',*['-load-pass-plugin='+str(B/'after.so' if p=='types' else OLD/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',target]);current=target
 run(name,'codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',d/'after.o'])
 run(name,'fields',[WK/'field-tool','--input',current,'--btf',IMAGE/'vmlinux','--table',d/'after.scalar','--load-table',d/'after.fields','--report',d/'after.sites'])
 same=(old/'after.fields').read_bytes()==(d/'after.fields').read_bytes();assert same,name
 row=dict(function=name,id=x['id'],authority_equal=same,changed=(old/'after.o').read_bytes()!=(d/'after.o').read_bytes(),before_sha256=hashlib.sha256((old/'after.o').read_bytes()).hexdigest(),after_sha256=hashlib.sha256((d/'after.o').read_bytes()).hexdigest());print(name,row['changed'],flush=True);return row
with ThreadPoolExecutor(max_workers=2) as pool:rows=list(pool.map(one,selection))
(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));print('objects',len(rows),'changed',sum(x['changed'] for x in rows),flush=True)
