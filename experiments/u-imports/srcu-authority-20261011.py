#!/usr/bin/env python3
"""One touched canonical SRCU body; WK owns all whole-image runs."""
import csv,gzip,hashlib,importlib.util,json,shlex,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2]; B=R/'.build/u-srcu-authority'; RAW=R/'results/u-srcu-authority-20261011'; RAW.mkdir(exist_ok=True)
T=R/'.build/u-cpu-bindings-next/tools'; K=R/'.build/wk-typed-store-5c4c21634/image'
B.mkdir(exist_ok=True)
def pack(n,d):
 p=RAW/(n+'.gz');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(d))
def run(n,a):
 p=subprocess.run(list(map(str,a)),capture_output=True);pack(n+'.log',json.dumps(dict(argv=list(map(str,a)),rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr);p.check_returncode();return p.stdout
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader','analysis','--system-libs'],text=True))
run('field-tool-build',['clang++-18',R/'tools/componentizer/idioms/field_write_table.cpp','-I'+str(R/'kernel/tools/lib'),'-I'+str(R/'kernel/tools/include'),*flags,'-std=c++17','-O2','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',B/'field-tool'])
run('host-fields',['python3',R/'tools/componentizer/idioms/test_field_write_table.py','--tool',B/'field-tool','--out',B/'host-fields'])
run('host-pointers',['python3',R/'tools/componentizer/idioms/test_pointer_field_facts.py','--tool',B/'field-tool','--out',B/'host-pointers'])
sys.path.insert(0,str(R/'experiments/wk-whole-kernel'))
s=importlib.util.spec_from_file_location('wk',R/'experiments/wk-whole-kernel/run.py'); w=importlib.util.module_from_spec(s);sys.modules[s.name]=w;s.loader.exec_module(w);w.KERNEL_BUILD=K
W=B/'srcu';W.mkdir(exist_ok=True)
stage,diagnostic,obj=w.lower(T,R/'.build/u-cpu-bindings-next/selected/54.bc',W,RAW/'compile')
assert stage=='compiled',(stage,diagnostic)
for arm,tool in [('before',T/'field-tool'),('after',B/'field-tool')]:
 run(arm+'-fields',[tool,'--input',W/'types.bc','--btf',K/'vmlinux','--table',B/(arm+'-scalar.tsv'),'--report',B/(arm+'-sites.tsv'),'--load-table',B/(arm+'-load.tsv')])
 for kind in ['scalar','sites','load']:pack(arm+'-'+kind+'.tsv',(B/(arm+'-'+kind+'.tsv')).read_bytes())
run('driver',[T/'driver','--input',W/'types.bc','--entry','__do_trace_initcall_level','--btf',K/'vmlinux','--out',B/'driver.bc'])
run('object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/'driver.bc','-o',B/'program.o'])
pack('program.o',(B/'program.o').read_bytes())
pack('types.bc',(W/'types.bc').read_bytes())
s=importlib.util.spec_from_file_location('guest',R/'experiments/u-imports/atomic-retry-20261011.py'); h=importlib.util.module_from_spec(s);s.loader.exec_module(h);h.BUILD=B;h.RAW=RAW
commands='/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'
for arm in ['before','after']:
 commands+=f'/loader /program.o /output/{arm} /{arm}.tsv > /output/{arm}.libbpf 2>&1\necho $? > /output/{arm}.rc\n'
files=[(T/'loader','loader'),(B/'program.o','program.o')]+[(B/(arm+'-load.tsv'),arm+'.tsv') for arm in ['before','after']]
out=h.guest('srcu-load',K/'arch/x86/boot/bzImage',commands,files)
for name,data in out.items():pack('loads/'+name,data)
rows=[]
for arm in ['before','after']:
 verdict=json.loads(out[arm+'.json']);log=out[arm+'.verifier'].decode(errors='replace')
 messages='; '.join(x for x in log.splitlines() if any(k in x for k in ['invalid ','field authority','type=','processed ','incompatible','not registered']))
 if verdict['stage']!='load':messages=out[arm+'.libbpf'].decode(errors='replace').strip().splitlines()[-1]
 sites=list(csv.DictReader((B/(arm+'-sites.tsv')).open(),delimiter='\t'))
 rows.append(dict(function='__do_trace_initcall_level',arm=arm,field_sites=sum(r['status']=='field' for r in sites),unresolved=sum(r['status']=='unresolved' for r in sites),**verdict,message=messages,raw=str(RAW.relative_to(R))))
assert [r['field_sites'] for r in rows]==[0,2] and rows[0]['unresolved']==2 and rows[1]['unresolved']==0
print(json.dumps(rows,indent=2),flush=True)
P=R/'experiments/u-imports/srcu-authority-20261011'
with Path(str(P)+'-verdicts.csv').open('w',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
paths=[T/'field-tool',B/'field-tool',T/'loader',T/'driver',B/'program.o',W/'types.bc',R/'.build/u-cpu-bindings-next/selected/54.bc',K/'arch/x86/boot/bzImage',K/'vmlinux']
with Path(str(P)+'-identities.csv').open('w',newline='') as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(['path','sha256']);writer.writerows((str(p),hashlib.file_digest(p.open('rb'),'sha256').hexdigest()) for p in paths)
fieldrows=[]
for arm in ['before','after']:
 for r in csv.DictReader((B/(arm+'-sites.tsv')).open(),delimiter='\t'):fieldrows.append(dict(scope='host source write analysis',arm=arm,**r))
with Path(str(P)+'-fields.csv').open('w',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=list(fieldrows[0]),lineterminator='\n');writer.writeheader();writer.writerows(fieldrows)
hostrows=[dict(scope='host diagnostics; no admission claim',group=group,controls=count,passed=count,read_promotions=0,annotations_added=0,raw=str(RAW.relative_to(R))) for group,count in [('field write table',30),('pointer field facts',20)]]
with Path(str(P)+'-host.csv').open('w',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=list(hostrows[0]),lineterminator='\n');writer.writeheader();writer.writerows(hostrows)
(B/'verdicts.json').write_text(json.dumps(rows,indent=2))
pack('verdicts.json',json.dumps(rows).encode())
for p in B.rglob('*'):
 if p.is_file() and ('host-fields' in p.parts or 'host-pointers' in p.parts):pack('host/'+str(p.relative_to(B)),p.read_bytes())
for p in [R/'tools/componentizer/idioms/field_write_table.cpp',R/'tools/componentizer/idioms/test_field_write_table.py',B/'field-tool',Path(__file__)]:pack('sources/'+p.name,p.read_bytes())
