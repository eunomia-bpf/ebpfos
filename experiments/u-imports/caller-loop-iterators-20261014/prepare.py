import json,gzip,subprocess,os,hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-caller-iterators-20261014';R=ROOT/'results/u-caller-iterators-20261014';PRIOR=ROOT/'.build/u-loop-regressions-20261014';P=ROOT/'.build/wk-whole-kernel/20261013T221458Z';identity=json.load(gzip.open(ROOT/'results/u-loop-regressions-20261014/identity.json.gz','rt'));group=json.load(gzip.open(ROOT/'results/u-loop-regressions-20261014/objects.json.gz','rt'))
env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']};env['EBPFOS_TYPE_BTF']=identity['kernel_build']+'/vmlinux'
def run(n,label,args):
 args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True);d=R/n;d.mkdir(exist_ok=True);(d/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stderr.decode(errors='replace')
def one(x):
 n=x['function'];d=B/n;d.mkdir(exist_ok=True);result=dict(function=n,arms={},members=x['members'],external=x['external'],indirect=x['indirect'])
 for arm,loop in [('before',ROOT/'.build/u-step-packets-20261014/after.so'),('after',B/'after.so')]:
  try:
   current=PRIOR/n/'memory-lowering.bc'
   for stage,plugins,passes in identity['lowering_stages'][4:]:
    if arm=='after' and stage=='refine':passes=passes.replace('ebpfos-scalar-arg-packets,','ebpfos-source-loop-iterators,ebpfos-scalar-arg-packets,')
    output=d/(arm+'-'+stage+'.bc');log=run(n,arm+'-'+stage,['opt-18',*['-load-pass-plugin='+str(loop if x=='loop-counts' else P/(x+'.so')) for x in plugins],'-passes='+passes,current,'-o',output]);current=output
    if stage=='refine':result['arms'][arm]={'lowered':'bounded_loop_callback '+n+' ' in log}
   run(n,arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',d/(arm+'.o')]);run(n,arm+'-fields',[P/'field-tool','--input',current,'--btf',identity['kernel_build']+'/vmlinux','--table',d/(arm+'.scalar'),'--load-table',d/(arm+'.fields'),'--report',d/(arm+'.sites')]);result['arms'][arm]['compiled']=True
  except subprocess.CalledProcessError as e:result['arms'].setdefault(arm,{})['error']=str(e.cmd[0:2])
 print(n,result['arms'],flush=True);return result
rows=[]
with ThreadPoolExecutor(max_workers=2) as pool:
 for x in pool.map(one,group):rows.append(x);(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
