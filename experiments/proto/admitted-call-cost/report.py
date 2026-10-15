#!/usr/bin/env python3
"""Check every retained timing result and extract bounded-size cost tables."""
from pathlib import Path
import argparse,collections,csv,gzip,io,json,math,re,statistics,subprocess
HERE=Path(__file__).resolve().parent
NAMES='hex_to_bin _bin2bcd _bcd2bin int_pow prandom_u32_state kstrtobool lcm lcm_not_zero intlog10 strlen strnlen strcmp strncmp strchr strrchr strncasecmp skip_spaces strspn strcspn strnchr strpbrk vfs_read.read-edge vfs_llseek.llseek-edge vfs_fsync_range.fsync-edge'.split()
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw

def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
def rows(name):return csv.DictReader(io.StringIO(read(name)))
def write(name,data):
 with (HERE/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
 assert (HERE/name).stat().st_size<=1000000

def q(data,p):
 data=sorted(data);return data[max(0,math.ceil(p*len(data))-1)]
def category(i):
 if i<3:return 'small_leaf'
 if i==3 or 9<=i<17:return 'iteration_budget'
 if i<6:return 'inserted_null_guard_eliminated'
 if i<9:return 'native_boundary'
 if i<21:return 'split_loop'
 return 'BTF_dispatch_call_region'
for name in ('run.py','shape.cpp','control.cpp','probe.c','bench.c','dispatch.bpf.c','abi.h'):
 assert (HERE/name).read_bytes()==gzip.decompress((raw/(name+'.gz')).read_bytes()),name
manifest=list(rows('manifest.csv'));assert len(manifest)==52
for label in ('native','compiled'):
 assert read(label+'/control.rc').strip()==read(label+'/module.rc').strip()=='0'
 assert read(label+'/clocksource').strip()=='kvm-clock'
 assert f'COMPLETE,mode={label},errors=0' in read(label+'/control.log')
 assert '7.1.8-00269-gb809cfaaf37b-dirty' in read(label+'/version')
assert json.loads(read('context.json'))['image_sha256']=='af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39'
oracle={}
for r in rows('native/oracle.csv'):
 key=tuple(int(r[k]) for k in ('id','cohort','repetitions','empty'))
 oracle[key]=tuple(int(r[k]) for k in ('result','digest','hash'))
assert len(oracle)==24*4*2*2
pairs=collections.defaultdict(dict);counts={};calls={};resumes=collections.defaultdict(set)
for label in ('native','compiled'):
 count=0;actual_calls=0
 for r in rows(label+'/samples.csv'):
  i,c,rep,t,e=map(int,(r['id'],r['cohort'],r['repetitions'],r['trial'],r['empty']))
  assert int(r['errors'])==int(r['exhausted'])==0
  assert tuple(int(r[k]) for k in ('result','digest','hash'))==oracle[i,c,rep,e]
  key=(i,r['variant'],int(r['copy']),c,rep,t)
  assert e not in pairs[key];pairs[key][e]=int(r['elapsed_ns'])
  if not e:actual_calls+=rep;resumes[(i,r['variant'],c,rep)].add(int(r['steps']))
  count+=1
 counts[label]=count;calls[label]=actual_calls
assert counts==dict(native=30336,compiled=190344),counts
stats={};latency=[];bins=collections.defaultdict(list)
for key,pair in pairs.items():assert set(pair)=={0,1};bins[key[:-1]].append((key[-1],pair[0],pair[1]))
for key,values in sorted(bins.items()):
 i,v,copy,c,rep=key;values.sort();trials=63 if v=='linear' else 127 if rep==1 else 31
 assert [x[0] for x in values]==list(range(trials))
 actual=[x[1]/rep for x in values];empty=[x[2]/rep for x in values];net=[(x[1]-x[2])/rep for x in values]
 r=dict(id=i,function=NAMES[i],category=category(i),variant=v,copy=copy,cohort=c,repetitions=rep,samples=len(values),actual_p50_ns=statistics.median(actual),actual_p95_ns=q(actual,.95),actual_p99_ns=q(actual,.99),actual_max_ns=max(actual),empty_p50_ns=statistics.median(empty),net_p50_ns=statistics.median(net),net_p25_ns=q(net,.25),net_p75_ns=q(net,.75),net_p99_ns=q(net,.99),negative_net_samples=sum(x<0 for x in net))
 stats[key]=r;latency.append(r)
write('latency.csv',latency)
programs=list(rows('compiled/programs.csv'));assert len(programs)==156
expected={(int(r['id']),r['variant'],copy) for r in manifest for copy in range(3)}
assert {(int(r['id']),r['variant'],int(r['copy'])) for r in programs}==expected
for r in programs:
 log=read('compiled/verifier-'+r['id']+'-'+r['variant']+'-'+r['copy']+'.log')
 m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log)
 assert m and m[2]=='1000000' and int(m[1])==int(r['verified_insns']) and int(m[1])>0
 r['function']=NAMES[int(r['id'])];r['limit']=1000000;r['source_scope']='full_body' if int(r['id'])<21 else 'call_region'
write('admission.csv',programs)
functions=list(rows('compiled/functions.csv'));write('functions.csv',functions)
assert {(int(r['id']),r['variant'],int(r['copy'])) for r in functions}==expected
resume_rows=[]
for (i,v,c,rep),values in sorted(resumes.items()):
 assert len(values)==1
 if 17<=i<21 and v!='native':resume_rows.append(dict(id=i,function=NAMES[i],variant=v,cohort=c,repetitions=rep,pending_group_returns=next(iter(values)),returns_per_call=next(iter(values))/rep))
write('resumption.csv',resume_rows)
# ELF symbol sizes for the unchanged-source native wrappers, not the module's whole text.
native_sizes={}
blob=raw/'native.o.gz'
import tempfile
with tempfile.TemporaryDirectory(prefix='px2-code-') as d:
 obj=Path(d)/'native.o';obj.write_bytes(gzip.decompress(blob.read_bytes()))
 text=subprocess.check_output(['nm','-S','--defined-only',obj],text=True)
 for line in text.splitlines():
  f=line.split()
  if len(f)==4 and re.fullmatch(r'body_\d+',f[3]):native_sizes[int(f[3][5:])]=int(f[1],16)
# Preserve actual in-guest JIT functions and addresses; do not confuse total-entry bytes with body bytes.
code=[]
for r in functions:
 i=int(r['id']);name=r['function']
 if name in ('body_'+str(i),'step_'+str(i),'parser_group_16','read_byte'):
  code.append(dict(id=i,function=NAMES[i],variant=r['variant'],copy=r['copy'],emitted_function=name,jit_bytes=r['jit_bytes'],native_wrapper_bytes=native_sizes.get(i,'') if name.startswith(('body_','step_')) else '',jit_address=r['address']))
write('code.csv',code)
# These are disassemblies of retained, admitted JIT bytes, never modified code.
shape_rows=[]
with tempfile.TemporaryDirectory(prefix='px2-disasm-') as d:
 for item in functions:
  if item['copy']!='0':continue
  i=int(item['id']);v=item['variant'];ordinal=int(item['ordinal'])
  siblings=[x for x in functions if x['id']==item['id'] and x['variant']==v and x['copy']=='0']
  offset=sum(int(x['jit_bytes']) for x in siblings if int(x['ordinal'])<ordinal);length=int(item['jit_bytes'])
  data=gzip.decompress((raw/'compiled'/('jit-'+str(i)+'-'+v+'-0.bin.gz')).read_bytes())[offset:offset+length]
  assert len(data)==length
  obj=Path(d)/'function.bin';obj.write_bytes(data)
  text=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','--no-show-raw-insn','--adjust-vma='+item['address'],obj],text=True)
  destination=raw/'jit-disassembly'/(str(i)+'-'+v+'-'+item['function']+'.log.gz');destination.parent.mkdir(exist_ok=True);destination.write_bytes(gzip.compress(text.encode()))
  instructions=[line.split(':',1)[1].strip() for line in text.splitlines() if re.match(r'^\s*[0-9a-f]+:\s',line)]
  frame=any(re.search(r'mov\s+%rsp,%rbp',line) for line in instructions)
  stack=sum('(%rsp)' in line or (frame and '(%rbp)' in line) for line in instructions)
  shape_rows.append(dict(id=i,function=NAMES[i],variant=v,emitted_function=item['function'],bytes=length,instructions=len(instructions),calls=sum(x.startswith(('call','lcall')) for x in instructions),conditional_branches=sum(bool(re.match(r'j(?!mp)[a-z]+\s',x)) for x in instructions),push_pop_instructions=sum(x.startswith(('push','pop')) for x in instructions),stack_memory_instructions=stack))
write('jit-shape.csv',shape_rows)
guard_rows=[]
with tempfile.TemporaryDirectory(prefix='px2-guards-') as d:
 for i in (4,5):
  obj=Path(d)/'input.o';obj.write_bytes(gzip.decompress((raw/'objects'/(str(i)+'-base.o.gz')).read_bytes()))
  text=subprocess.check_output(['llvm-objdump-18','-dr','--disassemble-symbols=body_'+str(i),obj],text=True)
  assert 'if r1 == 0x0' in text
  (raw/('guard-object-'+str(i)+'.log.gz')).write_bytes(gzip.compress(text.encode()))
  for copy in range(3):
   chunks={};addresses={}
   for v in ('base','plain'):
    siblings=[x for x in functions if x['id']==str(i) and x['variant']==v and x['copy']==str(copy)]
    target=next(x for x in siblings if x['function']=='body_'+str(i));ordinal=int(target['ordinal'])
    offset=sum(int(x['jit_bytes']) for x in siblings if int(x['ordinal'])<ordinal)
    data=gzip.decompress((raw/'compiled'/('jit-'+str(i)+'-'+v+'-'+str(copy)+'.bin.gz')).read_bytes())
    chunks[v]=data[offset:offset+int(target['jit_bytes'])];addresses[v]=int(target['address'])
   assert chunks['base'][-5]==chunks['plain'][-5]==0xe9
   return_targets={v:(addresses[v]+len(data)+int.from_bytes(data[-4:],'little',signed=True))%2**64 for v,data in chunks.items()}
   assert return_targets['base']==return_targets['plain']
   assert chunks['base'][:-4]==chunks['plain'][:-4]
   guard_rows.append(dict(id=i,function=NAMES[i],copy=copy,object_has_inserted_frame_null_branch=1,jit_instructions_match_except_return_displacement=1,same_return_target=1,base_jit_bytes=len(chunks['base']),plain_jit_bytes=len(chunks['plain'])))
write('null-guards.csv',guard_rows)
comparisons=[]
for i in range(24):
 v='base' if i<21 else 'indexed';c=3
 n=stats[i,'native',0,c,32];bs=[stats[i,v,k,c,32] for k in range(3)]
 singles=[float(r['elapsed_ns']) for r in rows('compiled/samples.csv') if int(r['id'])==i and r['variant']==v and r['cohort']==str(c) and r['repetitions']=='1' and r['empty']=='0']
 n1=stats[i,'native',0,c,1]
 comparisons.append(dict(id=i,function=NAMES[i],category=category(i),scope='full_body' if i<21 else 'call_region',cohort=c,native_batch_median_ns=n['actual_p50_ns'],bpf_batch_median_ns=statistics.median(r['actual_p50_ns'] for r in bs),bpf_copy_median_min_ns=min(r['actual_p50_ns'] for r in bs),bpf_copy_median_max_ns=max(r['actual_p50_ns'] for r in bs),native_single_median_ns=n1['actual_p50_ns'],bpf_single_median_ns=statistics.median(singles),native_single_p99_ns=n1['actual_p99_ns'],bpf_single_p99_ns=q(singles,.99),native_net_median_ns=n['net_p50_ns'],bpf_net_median_ns=statistics.median(r['net_p50_ns'] for r in bs),native_empty_batch_ns=n['empty_p50_ns'],bpf_empty_batch_ns=statistics.median(r['empty_p50_ns'] for r in bs)))
write('comparison.csv',comparisons)
controls=[]
for i in range(24):
 variants=[]
 if i in (4,5):variants.append(('base','plain','NULL_guard',32))
 if 9<=i<21:variants.append(('base','direct','checked_byte_access',32))
 if 17<=i<21:variants.extend([('base','group16','step_grouping',32),('base','unsplit','saved_state_and_resume',32)])
 if i>=21:variants.extend([('linear','indexed','BTF_scan',1),('indexed','bound','BTF_check_and_binding',32)])
 for before,after,kind,rep in variants:
  for copy in range(3):
   for c in range(4):
    a_stat=stats[i,before,copy,c,rep];b_stat=stats[i,after,copy,c,rep]
    trials=min(a_stat['samples'],b_stat['samples']);delta=[]
    for t in range(trials):
     aa=pairs[i,before,copy,c,rep,t];bb=pairs[i,after,copy,c,rep,t];delta.append(((aa[0]-aa[1])-(bb[0]-bb[1]))/rep)
    controls.append(dict(id=i,function=NAMES[i],control=kind,before=before,after=after,copy=copy,cohort=c,repetitions=rep,samples=trials,saving_median_ns=statistics.median(delta),saving_p25_ns=q(delta,.25),saving_p75_ns=q(delta,.75),before_net_median_ns=a_stat['net_p50_ns'],after_net_median_ns=b_stat['net_p50_ns']))
write('attribution.csv',controls)
attempts=[]
for folder in sorted((raw/'attempts').iterdir()):
 if not folder.is_dir():continue
 fail=folder/'failure.log.gz'
 outcome=gzip.decompress(fail.read_bytes()).decode().strip().splitlines()[-1] if fail.exists() else gzip.decompress((folder/'summary.txt.gz').read_bytes()).decode().strip() if (folder/'summary.txt.gz').exists() else 'completed; command or guest receipts retained'
 attempts.append(dict(attempt=folder.name,outcome=outcome))
write('attempts.csv',attempts)
summary=[dict(metric=k,value=v) for k,v in dict(full_source_bodies=21,dispatch_call_regions=3,admitted_forms=52,timed_resident_loads=156,native_samples=counts['native'],bpf_samples=counts['compiled'],native_function_calls=calls['native'],bpf_function_calls=calls['compiled'],result_errors=0,exhaustions_or_read_faults=0,cohorts=4,single_call_trials=127,linear_single_call_trials=63,batch_calls=32,batch_trials=31,resident_copies=3,verifier_limit=1000000,raw=str(raw)).items()]
write('measurement.csv',summary)
# A compact terminal result, including copy-sensitive controls rather than one selected load.
print(json.dumps(dict(summary=summary,comparison=comparisons,control_cohort3=[r for r in controls if r['cohort']==3 and r['copy']==0])))
