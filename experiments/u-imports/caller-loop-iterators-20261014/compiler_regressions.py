from pathlib import Path
import gzip,json,csv,subprocess,os
from concurrent.futures import ThreadPoolExecutor
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-caller-iterators-20261014';R=ROOT/'results/u-caller-iterators-20261014';W=ROOT/'.build/wk-whole-kernel/20261014T025937Z';WR=ROOT/'results/wk-20261014T025937Z'
identity=json.load(gzip.open(WR/'identity.json.gz','rt'));env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']};env['EBPFOS_TYPE_BTF']=identity['kernel_build']+'/vmlinux'
env.update(EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf',P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv',EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv')
selected=[x for x in csv.DictReader(open(ROOT/'docs/history/wk-runs/wk-20261014T025937Z-compiler-regressions.csv')) if x['change']=='lost'];assert len(selected)==11
def run(n,label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True,env=env);d=R/'compiler-regressions'/n;d.mkdir(parents=True,exist_ok=True);(d/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));return p

def one(x):
 n=x['function'];d=B/'compiler-regressions'/n;d.mkdir(parents=True,exist_ok=True);source=d/'source.bc';record=json.load(gzip.open(WR/'rows'/(x['id']+'.json.gz'),'rt'));digest=record['input_ir_hash'];source.write_bytes(gzip.decompress((ROOT/'results/wk-cache/blobs'/digest[:2]/(digest+'.gz')).read_bytes()));current=source
 for stage,plugins,passes in identity['lowering_stages'][:4]:
  out=d/(stage+'.bc');q=run(n,stage,['opt-18',*['-load-pass-plugin='+str(W/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',out]);q.check_returncode();current=out
 result=dict(x,arms={})
 for arm in ['before','after']:
  inp=current;rc=0
  for stage,plugins,passes in identity['lowering_stages'][4:]:
   if stage=='refine' and arm=='after':passes=passes.replace('ebpfos-scalar-arg-packets,','ebpfos-source-loop-iterators,ebpfos-scalar-arg-packets,')
   out=d/(arm+'-'+stage+'.bc');q=run(n,arm+'-'+stage,['opt-18',*['-load-pass-plugin='+str(B/'after.so' if arm=='after' and p=='loop-counts' else W/(p+'.so')) for p in plugins],'-passes='+passes,inp,'-o',out]);rc=q.returncode
   if rc:break
   inp=out
  if not rc:rc=run(n,arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',inp,'-o',d/(arm+'.o')]).returncode
  result['arms'][arm]=dict(compiled=rc==0,rc=rc)
 print(n,result['arms'],flush=True);return result
with ThreadPoolExecutor(max_workers=2) as pool:rows=list(pool.map(one,selected))
(R/'compiler-regressions.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
assert all(not x['arms']['before']['compiled'] and x['arms']['after']['compiled'] for x in rows)
print('compiler_recoveries=11')
