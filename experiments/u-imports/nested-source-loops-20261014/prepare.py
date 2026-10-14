from pathlib import Path
import gzip,json,subprocess,os
from concurrent.futures import ThreadPoolExecutor
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-nested-source-loops-20261014';R=ROOT/'results/u-nested-source-loops-20261014';PRIOR=ROOT/'.build/u-busybox-loop-group';P=PRIOR/'compiler';identity=json.load(gzip.open(ROOT/'results/u-busybox-loop-group-20261014/identity.json.gz','rt'));group=json.load(gzip.open(ROOT/'results/u-busybox-loop-group-20261014/prefixes.json.gz','rt'))
extra={x['function']:x for x in json.load(gzip.open(ROOT/'results/u-loop-regressions-20261014/objects.json.gz','rt'))};names=['btf_ctx_arg_idx','trace_probe_compare_arg_type','trace_probe_match_command_args','hash','htab_map_hash'];group+=[dict(extra[n],prefix=str(ROOT/'.build/u-loop-regressions-20261014'/n/'memory-lowering.bc'),cohort='remaining_regression' if n in names[:3] else 'preserved_control') for n in names];assert len(group)==76
# The two source cohorts use their own frozen later-stage plugins.
env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']};IMAGE=ROOT/'.build/p-binding-target-bulk-20261014/image';env['EBPFOS_TYPE_BTF']=str(IMAGE/'vmlinux')
def run(n,label,args):
 args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True);d=R/n;d.mkdir(exist_ok=True);(d/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stderr.decode(errors='replace')
def one(x):
 n=x['function'];d=B/n;d.mkdir(exist_ok=True);result=dict(function=n,cohort=x.get('cohort','loop_group'),arms={},members=x['members'],external=x['external'],indirect=x['indirect']);p=P if result['cohort']=='loop_group' else ROOT/'.build/wk-whole-kernel/20261013T221458Z';i=identity if result['cohort']=='loop_group' else json.load(gzip.open(ROOT/'results/u-loop-regressions-20261014/identity.json.gz','rt'))
 for arm in ['before','after']:
  try:
   current=Path(x['prefix'])
   for stage,plugins,passes in i['lowering_stages'][4:]:
    if stage=='refine':passes=passes.replace('ebpfos-scalar-arg-packets,','ebpfos-source-loop-iterators,ebpfos-scalar-arg-packets,')
    out=d/(arm+'-'+stage+'.bc');log=run(n,arm+'-'+stage,['opt-18',*['-load-pass-plugin='+str(B/(arm+'.so') if z=='loop-counts' else p/(z+'.so')) for z in plugins],'-passes='+passes,current,'-o',out]);current=out
    if stage=='refine':result['arms'][arm]={'iterator_log':[s for s in log.splitlines() if s.startswith('finite_memory_loop_iterator ')]}
   run(n,arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',d/(arm+'.o')]);run(n,arm+'-fields',[p/'field-tool','--input',current,'--btf',str(IMAGE/'vmlinux'),'--table',d/(arm+'.scalar'),'--load-table',d/(arm+'.fields'),'--report',d/(arm+'.sites')]);result['arms'][arm]['compiled']=True
  except subprocess.CalledProcessError as e:result['arms'].setdefault(arm,{})['error']=str(e.cmd[:2]);result['arms'][arm]['compiled']=False
 print(n,[(a,x['compiled']) for a,x in result['arms'].items()],flush=True);return result
rows=[]
with ThreadPoolExecutor(max_workers=2) as pool:
 for x in pool.map(one,group):rows.append(x);(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
identity['comparison_kernel_build']=str(IMAGE);(R/'identity.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode()))
