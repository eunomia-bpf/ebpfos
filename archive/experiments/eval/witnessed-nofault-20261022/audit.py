#!/usr/bin/env python3
"""Independent request, CPU-sum, source-call and price readback for private proc-dentry/PID graph."""
import argparse,collections,csv,gzip,json,math,re,statistics,subprocess,tarfile
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def stopped(raw,report=None):
 state=record(raw/'state.json.gz');manifest=record(raw/'compiler-results.json.gz');assert len(manifest)==1 and manifest[0]['function']=='copy_from_kernel_nofault_allowed'
 native=table(raw/'native.csv.gz');assert native==[dict(checked_requests='20480',source_calls='348160',direct_source_calls='4096',seed_values='4096',input_classes='1024',address_values='32',size_values='32',rejected_invalid_count='1')]
 assert record(raw/'host-differential.json.gz')['returncode']==0
 assert not state['compiled'] or not state['paired_complete'] or not state.get('cpu_complete')
 row=manifest[0];failure=row['reason'];stage=failure.split(':',1)[0]if ':'in failure else row['status'];owner='SC'if stage.startswith('bind-')else'P'if any(word in stage.lower()for word in ['asm','assembly','lift'])else'V';admissions=0
 sizes={};body_path=raw/'untimed/0-body.o.gz'
 if body_path.exists():
  import tempfile
  with tempfile.TemporaryDirectory(prefix='wk-child-body-',dir='/var/tmp')as directory:
   path=Path(directory)/'body.o';path.write_bytes(gzip.decompress(body_path.read_bytes()));symbols=subprocess.check_output(['llvm-nm-18','--print-size','--defined-only',path],text=True)
  sizes={line.split()[-1]:int(line.split()[1],16)for line in symbols.splitlines()if len(line.split())==4 and line.split()[2]=='T'};assert sizes['copy_from_kernel_nofault_allowed']>0 and all(value%8==0 for value in sizes.values())
 if stage=='bind-prototype':
  log=gzip.decompress((raw/'untimed/work/0/caller/bind-prototype.log.gz').read_bytes()).decode();assert 'incompatible compiled packet transport: copy_from_kernel_nofault_allowed'in log
 ir=subprocess.check_output(['llvm-dis-18',raw/'untimed/work/drivers/native.bc','-o','-'],text=True);assert re.search(r'call[^\n]*@copy_from_kernel_nofault_allowed\(',ir)and not re.search(r'define[^\n]*@pid_delete_dentry\(',ir)

 if state['compiled']:
  for path in sorted((raw/'paired').glob('copy-*/admission.csv.gz')):
   for item in table(path):
    admissions+=item['status']=='admitted'
    if item['status']!='admitted'and not failure:failure=item.get('message',str(item))
  if not failure:failure=state.get('error','incomplete KVM readback')
 source=gzip.decompress((raw/'untimed/source.bc.gz').read_bytes());
 import tempfile
 with tempfile.TemporaryDirectory(prefix='wk-nofault-source-',dir='/var/tmp')as directory:
  path=Path(directory)/'source.bc';path.write_bytes(source);source_text=subprocess.check_output(['llvm-dis-18',path,'-o','-'],text=True)
 assert re.search(r'@boot_cpu_data =[^\n]*zeroinitializer',source_text)
 native_symbols=subprocess.check_output(['llvm-nm-18',raw/'work/native-source.o'],text=True);native_global_present=any(line.split()[-1]=='boot_cpu_data'for line in native_symbols.splitlines()if line.split())
 proof=dict(function='copy_from_kernel_nofault_allowed',actual_KVM_attempts=state['KVM_boots'],compiled=state['compiled'],admissions=admissions,new_controlled_names=0,controlled_names_union=len({r['function']for r in table(raw/'baseline-coverage.csv.gz')if r['kind']=='controlled_coverage'}),controlled_denominator=279,compiler_failure=failure,compiler_stage=stage,owner_lane=owner,native_host_checked_requests=20480,native_host_source_calls=348160,native_host_direct_calls=4096,canonical_zero_boot_initializer=True,native_source_global_symbol_present=native_global_present,native_host_address_values=32,native_host_size_values=32,input_classes=1024,compiler_source_key=record(raw/'untimed/context.json.gz')['compiler_identity']['source_key'],new_agent_decisions=0,new_savings_credit_ns=0)
 archives=[]
 for path in sorted(raw.rglob('work.tar.gz')):
  count=0
  with tarfile.open(path,'r|gz')as stream:
   for item in stream:
    if item.isfile():assert stream.extractfile(item).read()==(path.parent/item.name).read_bytes();count+=1
  archives.append(dict(path=str(path.relative_to(raw)),files=count,byte_equal=True))
 proof.update(work_archives_byte_equal=len(archives),source_body_emitted=body_path.exists(),measurement_caller_emitted=(raw/'untimed/0.o.gz').exists(),source_body_instruction_slots=sizes.get('copy_from_kernel_nofault_allowed',0)//8,source_unit_instruction_slots=sum(sizes.values())//8)
 if(raw/'setup-refusal.json.gz').exists():
  prior=HERE.parents[2]/record(raw/'setup-refusal.json.gz')['run'];old=record(prior/'state.json.gz');assert old['KVM_boots']==old['native_checked']==0 and record(prior/'compiler-results.json.gz')[0]['status']=='harness_stop'
  setup_archives=0;paths=list(prior.rglob('work.tar.gz'));earlier=raw/'work-before-native-fix.tar.gz'
  if earlier.exists():paths.append(earlier)
  for path in paths:
   with tarfile.open(path,'r|gz')as stream:
    for item in stream:
     if item.isfile():assert stream.extractfile(item).read()==(path.parent/item.name).read_bytes()
   setup_archives+=1
  proof.update(setup_harness_stops=1,setup_KVM_attempts=0,preserved_setup_archives_byte_equal=setup_archives,batch_setup_fixes=2)
 if report:
  rows=list(csv.DictReader(report.open()));published={r['metric']:r['value']for r in rows if r['kind']=='readback'}
  assert not any(r['kind']in ['per_call_price','scale_price','admission']for r in rows)
  for key,value in proof.items():assert published[key]==str(value),(key,published.get(key),value)
  coverage=[r['function']for r in rows if r['kind']=='controlled_coverage'];baseline={r['function']for r in table(raw/'baseline-coverage.csv.gz')if r['kind']=='controlled_coverage'};assert len(coverage)==len(baseline)and set(coverage)==baseline
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'archive-readback.json.gz').write_bytes(gzip.compress(json.dumps(archives).encode()));print(json.dumps(proof));return proof

def audit(raw,report=None):
 baseline={r['function']for r in table(raw/'baseline-coverage.csv.gz')if r['kind']=='controlled_coverage'}
 if not record(raw/'state.json.gz').get('cpu_complete'):return stopped(raw,report)
 for receipt in [raw/'supervisor-exit.json.gz',raw/'cpu-scale/supervisor-exit.json.gz']:
  if receipt.exists():assert record(receipt)['returncode']==0
 assert record(raw/'paired/state.json.gz')['complete']and record(raw/'cpu-scale/state.json.gz')['complete']
 assert table(raw/'native.csv.gz')==[dict(checked_requests='20480',source_calls='348160',direct_source_calls='4096',seed_values='4096',input_classes='1024',address_values='32',size_values='32',rejected_invalid_count='1')]
 assert record(raw/'host-differential.json.gz')['returncode']==0 and table(raw/'untimed/manifest.csv.gz')==[dict(id='0',function='copy_from_kernel_nofault_allowed',entry='wk_cost_0',status='ready',reason='')]
 identity=record(raw/'untimed/context.json.gz')['compiler_identity'];assert identity['source_key']==identity['source_key_after'];original=gzip.decompress((raw/'untimed/0.o.gz').read_bytes());assert original==(raw/'paired/work/older.o').read_bytes()==(raw/'paired/work/latest.o').read_bytes()==(raw/'cpu-scale/work/nofault-addrs.o').read_bytes()
 source_ir=subprocess.check_output(['llvm-dis-18',raw/'untimed/work/drivers/native.bc','-o','-'],text=True);assert re.search(r'call[^\n]*@copy_from_kernel_nofault_allowed\(',source_ir)and '@wk_owned_child_wait_0_'in source_ir and not re.search(r'define[^\n]*@pid_delete_dentry\(',source_ir)
 symbols=subprocess.check_output(['llvm-nm-18','--print-size','--defined-only',raw/'untimed/work/native.o'],text=True);assert 'wk_nofault_addresses'in symbols
 source_rows=table(raw/'paired/report.csv.gz');prices={(int(r['copy']),r['arm']):r for r in source_rows if r['kind']=='call_price'};assert len(prices)==8
 requests=boundaries=admissions=cpu_sums=worker_readings=0;expected_prices={};numeric=0
 for copy in [1,2]:
  guest=raw/f'paired/copy-{copy}';cases=table(guest/'cases.csv.gz');index={(r['arm'],int(r['block']),int(r['count'])):r for r in cases};assert len(index)==len(cases)==768
  assert table(guest/'clock.csv.gz')==[dict(start='hpet',end='hpet')];a=table(guest/'admission.csv.gz');assert len(a)==3 and all(r['status']=='admitted'and r['result']=='0'for r in a);admissions+=len(a)
  checks=table(guest/'correctness.csv.gz');assert len(checks)==512 and all(r['result']==r['expected']for r in checks);boundaries+=len(checks)
  assert all(r['inner_sum_ns']=='0'and r['replays']=='16'for r in cases);summary=table(guest/'results.csv.gz')[0];assert int(summary['requests'])==len(cases)*16;requests+=int(summary['requests'])
  for arm in ['native','older','older-copy','latest']:
   v=[F(int(index[arm,b,16384]['job_ns'])-int(index[arm,b,4096]['job_ns']),16*(16384-4096))for b in range(48)];q=statistics.quantiles(v,n=4,method='inclusive');expected=dict(median_ns=statistics.median(v),q25_ns=q[0],q75_ns=q[2],nonpositive=sum(x<=0 for x in v));expected_prices[copy,arm]=expected
   for key,column in [('median_ns','ns_per_call'),('q25_ns','q25'),('q75_ns','q75')]:assert math.isclose(float(prices[copy,arm][column]),float(expected[key]),rel_tol=1e-12,abs_tol=1e-12);numeric+=1
 # The guest's source-call readback covers all independently loaded instances.
 paired_calls=record(raw/'paired/calls.json.gz');scale_calls=record(raw/'cpu-scale/calls.json.gz');assert len(paired_calls)==6 and len(scale_calls)==96 and all(int(r['source_calls'])>0 for r in paired_calls+scale_calls)
 cpu_expected={};signed=[]
 for copy in [1,2]:
  guest=raw/f'cpu-scale/copy-{copy}';cases=table(guest/'nofault-addrs-cases.csv.gz');idx={(r['arm'],int(r['block']),int(r['count']),int(r['workers'])):r for r in cases};assert len(idx)==len(cases)==1536
  a=table(guest/'nofault-addrs-admission.csv.gz');assert len(a)==48 and all(r['status']=='admitted'and r['result']=='0'for r in a);admissions+=len(a)
  checks=table(guest/'nofault-addrs-checks.csv.gz');assert len(checks)==4096 and all(r['result']==r['expected']for r in checks);boundaries+=len(checks)
  workers=table(guest/'nofault-addrs-workers.csv.gz');assert len(workers)==18432;grouped=collections.defaultdict(list)
  for r in workers:
   assert int(r['cpu'])==int(r['worker'])%8 and r['result']==r['expected']and r['requests']=='16';assert int(r['mask'])&(1<<int(r['worker']));grouped[r['arm'],int(r['block']),int(r['count']),int(r['workers'])].append(r);worker_readings+=1
  for key,r in idx.items():
   group=grouped[key];assert len(group)==int(r['workers'])and sum(int(x['cpu_ns'])for x in group)==int(r['cpu_total_ns'])and sum(int(x['requests'])for x in group)==int(r['requests']);cpu_sums+=1;requests+=int(r['requests'])
  for population in [8,16]:
   divisor=population*16*(16384-1024)
   for clock,column in [('task-clock','cpu_total_ns'),('wall','batch_ns')]:
    native=[int(idx['native',b,16384,population][column])-int(idx['native',b,1024,population][column])for b in range(48)]
    for arm in ['native','compiled-a','compiled-b','compiled-c']:
     values=[int(idx[arm,b,16384,population][column])-int(idx[arm,b,1024,population][column])for b in range(48)];v=sorted(F(x,divisor)for x in values);expected=dict(median_ns=(v[23]+v[24])/2,p05_ns=v[2],p95_ns=v[45],nonpositive=sum(x<=0 for x in values),ratio_available=int(all(n>0 for n in native)))
     if expected['ratio_available']:
      ratios=sorted(F(a,b)for a,b in zip(values,native));expected.update(ratio_median=(ratios[23]+ratios[24])/2,ratio_p95=ratios[45])
     cpu_expected[copy,population,clock,arm]=expected
     signed.extend(dict(copy=copy,workers=population,clock=clock,arm=arm,block=b,difference_ns=values[b],native_difference_ns=native[b],extra_calls=divisor)for b in range(48))
 assert requests==614400 and boundaries==9216 and admissions==102 and cpu_sums==3072 and worker_readings==36864
 archives=[]
 for path in sorted(raw.rglob('work.tar.gz')):
  count=size=0
  with tarfile.open(path,'r|gz')as stream:
   for member in stream:
    if member.isfile():assert stream.extractfile(member).read()==(path.parent/member.name).read_bytes(),member.name;count+=1;size+=member.size
  archives.append(dict(path=str(path.relative_to(raw)),files=count,bytes=size,byte_equal=True))
 assert len(archives)==4
 if report:
  rows=list(csv.DictReader(report.open()));baseline={r['function']for r in table(raw/'baseline-coverage.csv.gz')if r['kind']=='controlled_coverage'};coverage=[r for r in rows if r['kind']=='controlled_coverage'];assert len(coverage)==len(baseline|{'copy_from_kernel_nofault_allowed'}) and{r['function']for r in coverage}==baseline|{'copy_from_kernel_nofault_allowed'}
  p={(int(r['copy']),r['arm']):r for r in rows if r['kind']=='per_call_price'};c={(int(r['copy']),int(r['workers']),r['clock'],r['arm']):r for r in rows if r['kind']=='scale_price'};assert len(p)==8 and len(c)==32
  for key,row in p.items():
   native=expected_prices[key[0],'native']['median_ns'];assert math.isclose(float(row['native_ns']),float(native),rel_tol=1e-12)and math.isclose(float(row['ratio_native']),float(expected_prices[key]['median_ns']/native),rel_tol=1e-12);numeric+=2
  summaries={int(r['workers']):r for r in rows if r['kind']=='CPU_summary'};assert set(summaries)=={8,16}
  for workers,row in summaries.items():
   group=[cpu_expected[copy,workers,'task-clock',arm]for copy in [1,2]for arm in ['compiled-a','compiled-b','compiled-c']];eligible=all(r['ratio_available']and not r['nonpositive']for r in group);assert int(row['eligible'])==int(eligible);numeric+=1
   if eligible:
    for key in ['ratio_median','ratio_p95']:assert math.isclose(float(row['paired_'+key]),float(max(r[key]for r in group)),rel_tol=1e-12);numeric+=1
  for published,expected in [(p,expected_prices),(c,cpu_expected)]:
   for key,values in expected.items():
    for field,value in values.items():assert math.isclose(float(published[key][field]),float(value),rel_tol=1e-12,abs_tol=1e-12),(key,field);numeric+=1
    if 'ratio_available'in values and not values['ratio_available']:assert published[key]['ratio_median']==published[key]['ratio_p95']==''
 source=gzip.decompress((raw/'untimed/source.bc.gz').read_bytes());
 import tempfile
 with tempfile.TemporaryDirectory(prefix='wk-nofault-source-',dir='/var/tmp')as directory:
  path=Path(directory)/'source.bc';path.write_bytes(source);source_text=subprocess.check_output(['llvm-dis-18',path,'-o','-'],text=True)
 assert re.search(r'@boot_cpu_data =[^\n]*zeroinitializer',source_text)
 native_symbols=subprocess.check_output(['llvm-nm-18',raw/'work/native-source.o'],text=True);native_global_present=any(line.split()[-1]=='boot_cpu_data'for line in native_symbols.splitlines()if line.split())
 proof=dict(function='copy_from_kernel_nofault_allowed',actual_KVM_attempts=4,admissions=admissions,paired_admissions=6,scale_admissions=96,source_JIT_instances=102,source_JIT_call_sites=sum(int(r['source_calls'])for r in paired_calls+scale_calls),boot_cpu_bytes=336,address_classes=32,size_classes=32,timed_requests=requests,boundary_checks=boundaries,CPU_worker_readings=worker_readings,exact_CPU_sum_groups=cpu_sums,native_host_checked_requests=20480,native_host_source_calls=348160,native_host_direct_calls=4096,canonical_zero_boot_initializer=True,native_source_global_symbol_present=native_global_present,native_host_address_values=32,native_host_size_values=32,input_classes=1024,new_controlled_names=int('copy_from_kernel_nofault_allowed'not in baseline),controlled_names_union=len(baseline|{'copy_from_kernel_nofault_allowed'}),controlled_denominator=279,work_archives_byte_equal=len(archives),independent_numeric_fields=numeric,compiler_source_key=identity['source_key'],new_agent_decisions=0,new_savings_credit_ns=0)
 if report:
  count_rows={r['metric']:r['value']for r in rows if r['kind']=='readback'}
  for key,value in proof.items():
   if key!='independent_numeric_fields':assert count_rows[key]==str(value),key
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'archive-readback.json.gz').write_bytes(gzip.compress(json.dumps(archives).encode()));(raw/'signed-scale-differences.json.gz').write_bytes(gzip.compress(json.dumps(signed).encode()));(raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw.absolute(),a.report)
