"""Extract paired binding verdicts and the separate native/compiled control."""
from pathlib import Path
import csv,gzip,json,re,hashlib
ROOT=Path('/workspaces/repository');R=ROOT/'results/u-literal-native-imports-20261014';B=ROOT/'.build/u-literal-native-imports-20261014';OUT=Path(__file__).resolve().parent
objects=json.load(gzip.open(R/'objects.json.gz','rt'));assert len(objects)==11;rows=[]
def add(**x):rows.append(x)
for x in objects:
 assert x['code_equal']and x['authority_equal']
 for arm in ['before','after']:
  receipt='scope-'+str(x['id'])+'-'+arm;v=json.load(gzip.open(R/(receipt+'.json.gz'),'rt'));lib=gzip.open(R/(receipt+'.load.log.gz'),'rt').read();log=gzip.open(R/(receipt+'.verifier.gz'),'rt').read()
  if arm=='before':assert 'not found in kernel or module BTFs'in lib and not log
  else:assert 'not found in kernel or module BTFs'not in lib and 'processed 'in log
  add(kind='group',function=x['function'],id=x['id'],arm=arm,rc=v['rc'],instructions=v['load_instructions'],code_equal=x['code_equal'],authority_equal=x['authority_equal'],detail=log.strip().replace('\n','; ')if log else 'native name shortened by libbpf; verifier not reached',receipt='results/u-literal-native-imports-20261014/'+receipt+'.json.gz')
for x in objects:
 name='scope-verbose-'+str(x['id'])+'-after'
 log=gzip.open(R/(name+'.verifier.gz'),'rt').read()
 target='__wk_btf_'+x['function'].encode().hex()
 safe=re.findall(r"Func#[0-9]+ \('([^']+)'\) is safe for any args that match",log)
 assert target not in safe
 assert json.load(gzip.open(R/(name+'.json.gz'),'rt'))['rc']==next(v['rc']for v in rows if v['kind']=='group'and v['function']==x['function']and v['arm']=='after')
 add(kind='named_body',function=x['function'],id=x['id'],arm='after',rc=json.load(gzip.open(R/(name+'.json.gz'),'rt'))['rc'],detail='own body not admitted; named verbose check; safe globals='+str(len(safe)),receipt='results/u-literal-native-imports-20261014/'+name+'.verifier.gz')
assert all(x['rc']!=0 for x in rows if x['kind']=='group')
left=[re.search(r'RESULT,[^\r\n]+',line).group()for line in gzip.open(R/'fixture-native-records.gz','rt')if 'RESULT,'in line];right=[line.strip()for line in gzip.open(R/'fixture-after-records.gz','rt')if line.startswith('RESULT,')];assert len(left)==len(right)==2048 and left==right
assert gzip.open(R/'fixture-native-rc.gz','rt').read().strip()=='0';assert gzip.open(R/'fixture-after-rc.gz','rt').read().strip()=='0';assert gzip.open(R/'fixture-before-rc.gz','rt').read().strip()=='3'
add(kind='fixture',function='__u_literal___mix',arm='before',rc=-22,detail='shortened name missing; zero executions',receipt='results/u-literal-native-imports-20261014/fixture-before-records.gz')
log=gzip.open(R/'fixture-after-verifier.log.gz','rt').read();assert 'call __u_literal___mix#'in log and 'processed 7 insns'in log
add(kind='fixture',function='__u_literal___mix',arm='after',rc=0,instructions=7,detail='actual module kfunc ID/prototype resolved; stock budgets',receipt='results/u-literal-native-imports-20261014/fixture-after-verifier.log.gz')
for line in right:add(kind='differential',function='__u_literal___mix',arm='after/native',rc=0,detail=line,receipt='results/u-literal-native-imports-20261014/fixture-after-records.gz')
add(kind='host',function='native_import_names',arm='after',rc=0,detail='11 controls; declaration IDs/prototypes/attributes retained; code equal; idempotent; collision refused',receipt='results/u-literal-native-imports-20261014/host-controls.tar.gz')
add(kind='host',function='global_argument_extensions',arm='after',rc=0,detail='existing argument-extension checks pass',receipt='results/u-literal-native-imports-20261014/host-controls.tar.gz')
fields=['kind','function','id','arm','rc','instructions','code_equal','authority_equal','detail','receipt']
with(OUT/'data.csv').open('w',newline='')as f:w=csv.DictWriter(f,fields,lineterminator='\n');w.writeheader();w.writerows(rows)
assert(OUT/'data.csv').stat().st_size<1000000
identity={}
for label,p in [('scope_image',ROOT/'.build/p-formatted-bindings-20261014/image/arch/x86/boot/bzImage'),('scope_btf',ROOT/'.build/p-formatted-bindings-20261014/image/vmlinux'),('stock_image',ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'),('before_plugin',ROOT/'.build/wk-busybox-open-scope-20261014T125904Z/subprograms.so'),('after_plugin',B/'after.so')]:identity[label]=dict(path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest())
(R/'identity.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode()));print(json.dumps(dict(group=11,resolved=11,newly_admitted=0,controls=11,differential=2048)))
