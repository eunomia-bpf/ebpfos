#!/usr/bin/env python3
"""Extract the Linux-source native journal KVM controls and amortized costs."""
import argparse,csv,gzip,hashlib,io,json,math,re,statistics,sys
from collections import defaultdict
from pathlib import Path

def main(arguments=None):
 arguments=list(sys.argv[1:] if arguments is None else arguments)
 if arguments[:1]==['image-versions']:
  from runtime.native.native_image_report import main as image_report
  return image_report(arguments[1:])
 if arguments[:1]==['scale']:
  parser=argparse.ArgumentParser(description='Check large native journal transactions and paired stop controls')
  parser.add_argument('--raw',type=Path,required=True);parser.add_argument('--csv',type=Path,required=True)
  parser.add_argument('--modules',action='store_true',help='Check appended module generations and retirement as well')
  args=parser.parse_args(arguments[1:])
  from runtime.native.native_scale import report,module_report
  return (module_report if args.modules else report)(args.raw,args.csv)
 if arguments[:1]==['linux-units']:
  parser=argparse.ArgumentParser(description='Check native Linux inline units and source generations in KVM')
  parser.add_argument('--raw',type=Path,required=True);parser.add_argument('--csv',type=Path,required=True)
  parser.add_argument('--large-csv',type=Path)
  parser.add_argument('--task-csv',type=Path)
  parser.add_argument('--oracle',choices=['lcm','cmdline','math','constant','sha256','cppc','threads','devkmsg','loadavg','ntp','string','uuid','guid','logbuf','prandom'],default='lcm')
  parser.add_argument('--constant-function');parser.add_argument('--constant-base',type=int)
  args=parser.parse_args(arguments[1:])
  if args.oracle=='constant' and (not args.constant_function or args.constant_base is None):parser.error('constant oracle needs --constant-function and --constant-base')
  return linux_units_report(args.raw,args.csv,args.large_csv,args.task_csv,oracle=args.oracle,
   constant=dict(function=args.constant_function,base=args.constant_base) if args.oracle=='constant' else None)
 if arguments[:1]==['units']:
  parser=argparse.ArgumentParser(description='Check complete native source-unit transactions in KVM')
  parser.add_argument('--raw',type=Path,required=True);parser.add_argument('--csv',type=Path,required=True)
  parser.add_argument('--refusal',type=Path,required=True)
  parser.add_argument('--host-controls',type=int,required=True)
  args=parser.parse_args(arguments[1:]);return units_report(args.raw,args.refusal,args.csv,args.host_controls)
 if arguments[:1]==['generations']:
  parser=argparse.ArgumentParser(description='Check native journal generations and retained KVM timings')
  parser.add_argument('--raw',type=Path,required=True);parser.add_argument('--csv',type=Path,required=True)
  args=parser.parse_args(arguments[1:]);return generations_report(args.raw,args.csv)
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--csv',type=Path,required=True);p.add_argument('--host-controls',type=int,required=True);p.add_argument('--canonical-functions',type=int,required=True);p.add_argument('--prepared-units',type=int,required=True);p.add_argument('--prior-csv',type=Path);a=p.parse_args(arguments)
 def raw(name):return gzip.decompress((a.raw/'run/native-link'/(name+'.gz')).read_bytes()).decode()
 assert raw('controller.rc').strip()=='0'
 assert raw('clock-before').strip()==raw('clock-after').strip()=='tsc'
 ops=list(csv.DictReader(io.StringIO(raw('transactions.csv'))));checks=list(csv.DictReader(io.StringIO(raw('entry-bytes.csv'))))
 assert checks and all(int(r['matched']) for r in checks)
 original=checks[0]['actual']
 for r in checks:
  if int(r['generation']):
   data=bytes.fromhex(r['actual']);assert data[0]==0xe9
   assert int(r['site'],16)+5+int.from_bytes(data[1:],'little',signed=True)==int(r['expected_target'],16)
  else:assert r['actual']==original
 def selected(label):return [r for r in ops if r['step']==label]
 assert [int(r['result']) for r in selected('invalid-last-member')]==[-91]
 assert all(int(r['result'])==-16 for r in selected('retire-active-source')) and selected('retire-active-source')
 assert all(int(r['result'])==-116 for r in selected('stale-from')) and selected('stale-from')
 assert [int(r['result']) for r in selected('pinned-source')]==[-11]
 assert [int(r['result']) for r in selected('retired-source-id')]==[-116,-116]
 assert [int(r['result']) for r in selected('unload-source')]==[0]
 assert [int(r['result']) for r in selected('close')]==[0]
 receipts=[json.loads(line) for line in raw('workloads.jsonl').splitlines()]
 assert len(receipts)==len(checks) and all(not r.get('errno') for r in receipts)
 behavior_cases=0
 for window in range(len(receipts)):
  lines=raw('workload'+str(window)+'.stdout').splitlines();assert lines
  generation=0 if not window else [1,2,1,0][(window-1)%4]
  for line in lines:
   fields=line.split(',');row=dict(zip(fields[::2],fields[1::2]))
   assert int(row['generation'])==generation
   assert row['actual']==row['expected']
   behavior_cases+=1
 costs=defaultdict(list);calls_total=0
 for generation,sample,calls,ns in csv.reader(io.StringIO(raw('source-cost.csv'))):
  assert int(calls)>0;calls_total+=int(calls);costs[int(generation)].append(int(ns)/int(calls))
 assert set(costs)=={0,1,2} and all(costs.values())
 switches=[r for r in ops if r['step'].startswith('switch-')]
 assert len(switches)==len(receipts)-1 and all(not int(r['result']) for r in switches)
 times=[int(r['end_ns'])-int(r['begin_ns']) for r in switches]
 retired=selected('retire-source-attempt');assert sum(not int(r['result']) for r in retired)==2
 result=[]
 def add(metric,value,unit,scope):result.append([metric,value,unit,scope])
 add('canonical_image_functions',a.canonical_functions,'functions','fixed denominator; actual KVM image is a focused configured build')
 add('source_units_prepared',a.prepared_units,'functions','prior source/DWARF preparation; not executed relinkability')
 add('whole_image_relinkable','','functions','unmeasured; private ABI/imports and complete unit construction remain open')
 add('changed_Linux_entries_executed',1,'functions',checks[0]['function']+'; original Linux entry')
 add('changed_source_versions',2,'versions','changed source compiled by native-build; no handwritten replacement body')
 add('source_journal_switches',len(switches),'switches','single ftrace entry; includes existing post-update stop_machine')
 add('source_switch_p50',statistics.median(times),'ns','single ftrace entry; not a large atomic transaction')
 add('source_switch_max',max(times),'ns','single-entry switches; no tail-distribution claim')
 add('entry_readbacks',len(checks),'entries','independent direct JMP decoding or exact original NOP restoration')
 add('behavior_cases',behavior_cases,'cases','workload actual/expected pairs; successful supervised receipts')
 add('workload_receipts',len(receipts),'receipts','RT owned process subtrees; all successful')
 add('benchmark_calls',calls_total,'calls','batch calls counted by workload; clock once at each batch endpoint')
 for g,values in sorted(costs.items()):
  add('source_call_p50_generation_'+str(g),statistics.median(values),'ns/call','amortized syscall+caller-loop mean; not isolated body latency')
  add('source_call_batches_generation_'+str(g),len(values),'batches','one boot; baseline interleaved with both changed versions')
  if g:add('source_call_delta_generation_'+str(g),statistics.median(values)-statistics.median(costs[0]),'ns/call','difference of batch medians; includes changed code generation and system variation')
 add('retirement_attempts',len(retired),'attempts','same native journal ioctl; all raw attempts retained')
 for i,r in enumerate(r for r in retired if not int(r['result'])):
  add('source_retirement_'+str(i+1),int(r['end_ns'])-int(r['begin_ns']),'ns','RCU and RCU tasks grace periods plus reliable stack audit')
 add('source_module_unloads',1,'modules','pinned EWOULDBLOCK before retirement; ordinary delete_module after both generations retire')
 add('host_controls',a.host_controls,'controls','real Clang/LLVM; diagnostic only, not KVM evidence')
 # Preserve the prior large-transaction measurement as an explicitly separate
 # scope. This step neither reruns nor upgrades its fixture coverage.
 prior=a.prior_csv
 wanted={'transaction_functions','journal_generations','switch_p50_without_extra_stop_machine','switch_p50_with_extra_stop_machine'}
 for row in csv.DictReader(prior.open()) if prior else []:
  if row['metric'] in wanted:add('prior_'+row['metric'],row['value'],row['unit'],'separate run08: '+row['scope'])
 with a.csv.open('w') as stream:
  writer=csv.writer(stream,lineterminator='\n');writer.writerow(['metric','value','unit','scope']);writer.writerows(result)
 print(json.dumps(dict(calls=calls_total,cost_p50={g:statistics.median(v) for g,v in costs.items()},switch_p50_ns=statistics.median(times),retirement_attempts=len(retired))))

CMDLINE_INPUTS = ['quiet colour=blue', 'other quiet colour=blue tail',
 'other|quiet|colour=blue|tail', 'other:quiet:colour=blue:tail',
 'other;quiet;colour=blue;tail', 'other@quiet@colour=blue@tail',
 'other#quiet#colour=blue#tail', 'quietly colour=',
 'x colour=first colour=last', 'x colour=longvalue tail', '']

def cmdline_expected(index,generation):
 delimiters='\x01-\x20'+(re.escape('|:;@#'[generation-1]) if generation else '')
 boolean,length,buffer=0,-1,''
 for match in re.finditer('[^'+delimiters+']+',CMDLINE_INPUTS[index]):
  word=match.group()
  if word=='quiet' and not boolean:boolean=match.start()+1
  if word.startswith('colour='):length,buffer=len(word)-7,word[7:14]
 return boolean,length,buffer

def linux_units_report(raw_directory,csv_path,large_csv=None,task_csv=None,*,oracle='lcm',constant=None):
 root=Path(raw_directory)
 def raw(name):return gzip.decompress((root/'native-link'/(name+'.gz')).read_bytes()).decode()
 assert raw('controller.rc').strip()=='0'
 assert raw('clock-before').strip()==raw('clock-after').strip()=='tsc'
 operations=list(csv.DictReader(io.StringIO(raw('transactions.csv'))))
 checks=list(csv.DictReader(io.StringIO(raw('entry-bytes.csv'))))
 plan=json.loads(gzip.decompress((root/'unit.json.gz').read_bytes()))
 assert oracle in ['lcm','cmdline','math','constant','sha256','cppc','threads','devkmsg','loadavg','ntp','string','uuid','guid','logbuf','ratelimit','prandom']
 cmdline=oracle=='cmdline'
 math_units=oracle=='math'
 constant_unit=oracle=='constant'
 sha256_unit=oracle=='sha256'
 cppc_unit=oracle=='cppc'
 threads_unit=oracle=='threads'
 devkmsg_unit=oracle=='devkmsg'
 loadavg_unit=oracle=='loadavg'
 ntp_unit=oracle=='ntp'
 string_unit=oracle=='string'
 uuid_unit=oracle=='uuid'
 guid_unit=oracle=='guid'
 logbuf_unit=oracle=='logbuf'
 ratelimit_unit=oracle=='ratelimit'
 prandom_unit=oracle=='prandom'
 source_names=['myisspace'] if cmdline else ['intlog10','intlog2','lcm'] if math_units else ['lcm']
 symbols=['cmdline_find_option','cmdline_find_option_bool'] if cmdline else ['intlog10','intlog2','lcm','lcm_not_zero'] if math_units else ['lcm','lcm_not_zero']
 if constant_unit:source_names=symbols=[constant['function']]
 if sha256_unit:source_names=symbols=['sha256_blocks_generic']
 if cppc_unit:source_names=symbols=['cppc_get_auto_act_window']
 if threads_unit:source_names=symbols=['sysctl_max_threads']
 if devkmsg_unit:source_names=symbols=['devkmsg_sysctl_set_loglvl']
 if loadavg_unit:source_names=['get_avenrun'];symbols=['__x64_sys_sysinfo','get_avenrun','loadavg_proc_show']
 if ntp_unit:source_names=symbols=['ntp_adjtimex']
 if string_unit:source_names=['_proc_do_string'];symbols=['proc_dostring']
 if uuid_unit:source_names=symbols=['uuid_parse']
 if guid_unit:source_names=['guid_parse'];symbols=['acpi_osc_handshake','acpi_run_osc','guid_parse']
 if logbuf_unit:source_names=symbols=['log_buf_addr_get','log_buf_len_get']
 if ratelimit_unit:source_names=symbols=['printk_timed_ratelimit']
 if prandom_unit:source_names=symbols=['prandom_u32_state']
 cost_symbols=['guid_parse'] if guid_unit else ['get_avenrun'] if loadavg_unit else symbols
 assert plan['functions']==source_names and plan['symbols']==symbols
 if cmdline:
  units=json.loads(gzip.decompress((root.parent/'units/units.json.gz').read_bytes()))
  unit,=[row for row in units if row['source_name']=='myisspace']
  assert unit['origin']=='dwarf_inline' and not unit['native_definitions'] and unit['symbols']==symbols
 baseline={r['function']:r['actual'] for r in checks if int(r['round'])==-1}
 assert set(baseline)==set(plan['symbols'])
 for row in checks:
  assert int(row['matched'])==1
  if not int(row['generation']):assert row['actual']==baseline[row['function']]
  else:
   code=bytes.fromhex(row['actual']);assert code[0]==0xe9
   assert int(row['site'],16)+5+int.from_bytes(code[1:],'little',signed=True)==int(row['expected_target'],16)
 assert [int(r['result']) for r in operations if r['step']=='unit-atomic-preflight']==([0] if len(symbols)>1 else [])
 appended=[int(r['result']) for r in operations if r['step'].startswith('append-')]
 assert appended==[3,4,5]
 switches=[r for r in operations if r['step'].startswith(('switch-','generation-','scale-module','restore-before'))]
 assert all(int(r['result'])==0 for r in switches)
 assert [int(r['result']) for r in operations if r['step']=='invalid-module-final-member']==[-91]
 assert [int(r['result']) for r in operations if r['step']=='partial-module-unit']==[-22]
 assert [int(r['result']) for r in operations if r['step']=='retire-active']==[-16]
 assert all(int(r['result'])==-116 for r in operations if r['step'] in ['retired-id','retired-source-id'])
 unloads=[r for r in operations if r['step'].startswith('unload-')]
 assert len(unloads)==4 and all(int(r['result'])==0 for r in unloads)
 receipts=[json.loads(line) for line in raw('workloads.jsonl').splitlines()]
 generations=[0]+[int(r['to']) for r in operations if r['step'].startswith(('switch-','generation-'))]
 assert len(receipts)==len(generations) and all(not r.get('errno') for r in receipts)
 costs=defaultdict(list);cases=0;calls=0
 prandom_reference=None
 if prandom_unit:
  from runtime.native.native_prandom import PrandomReference
  prandom_reference=PrandomReference(gzip.decompress((root.parent/'native/native-source/native-source.csv.gz').read_bytes()).decode())
 sha256_reference={}
 if sha256_unit:
  text=gzip.decompress((root.parent/'native/native-source/native-source.csv.gz').read_bytes()).decode()
  for fields in csv.reader(io.StringIO(text)):
   if fields[0]=='digest':
    index,count=map(int,fields[1:3]);assert index not in sha256_reference and len(fields)==11
    sha256_reference[index]=(count,[int(word,16) for word in fields[3:]])
  assert sorted(sha256_reference)==list(range(8))
  assert [sha256_reference[i][0] for i in range(8)]==[1,1,1,2,2,3,4,4]
  for index,message in [(0,b''),(1,b'abc')]:
   digest=hashlib.sha256(message).digest()
   assert sha256_reference[index][1]==[int.from_bytes(digest[i:i+4],'big') for i in range(0,32,4)]
 def check_digest(fields,generation):
  assert sha256_unit
  index,count=map(int,fields[1:3]);assert index in sha256_reference and len(fields)==11
  blocks,expected=sha256_reference[index];expected=list(expected);expected[0]=(expected[0]+generation)&0xffffffff
  assert count==blocks and [int(word,16) for word in fields[3:]]==expected
 def log_expected(shift,generation):
  value=(shift<<24)+generation
  return value,((value*646456993)>>31)+generation
 thread_state=None
 def check_threads(fields,generation,base):
  index,expected,state,visible=map(int,fields[1:]);assert 0<=index<6
  if not index:base=expected
  assert base is not None and expected==base+[0,-8,-4,4,8,0][index]
  assert state==expected and visible==expected+generation
  return base
 def check_devkmsg(fields,generation,index):
  assert len(fields)==6 and int(fields[1])==index and 0<=index<7
  expected=['ratelimit','on','on','off','off','ratelimit','ratelimit'][index]
  assert int(fields[2])==((22+generation) if index in [2,4,6] else 0)
  assert int(fields[3])==[0,1,1,2,2,0,0][index] and fields[4:]==[expected,expected]
 def check_loadavg(fields,generation,index):
  values=list(map(int,fields[1:]));assert len(values)==12
  case,offset,shift=values[:3];assert case==index and 0<=case<8 and shift==case%5
  mask=(1<<64)-1
  assert offset==(case*7 if case<4 else mask-3)
  inputs=values[3:6];outputs=values[6:9];after=values[9:12]
  assert inputs==[case*16+i if case<4 else mask-case-i for i in range(3)]
  assert after==inputs and outputs==[(((value+offset+generation*32)&mask)<<shift)&mask for value in inputs]
 def check_loadavg_callers(fields,generation,index):
  assert len(fields)==14 and int(fields[1])==index and 0<=index<8
  before=list(map(int,fields[2:5]));loads=list(map(int,fields[5:8]));after=list(map(int,fields[11:14]));mask=(1<<64)-1
  assert before==after and loads==[((value+generation*32)<<5)&mask for value in before]
  for value,visible in zip(before,fields[8:11]):
   rounded=(value+10+generation*32)&mask
   assert visible==str(rounded>>11)+'.'+format(((rounded&2047)*100)>>11,'02d')
 def check_loadavg_batch(fields,generation,index):
  values=list(map(int,fields[1:]));assert len(values)==7 and values[0]==index
  assert values[1:4]==values[4:7]
  return sum(((value+13+generation*32)<<2)&((1<<64)-1) for value in values[1:4])&((1<<64)-1)
 ntp_initial=None
 def check_ntp(fields,generation,index,initial):
  values=list(map(int,fields[1:]));assert len(values)==8
  case,input,expected,visible,reset,written,read,cleared=values
  assert case==index and 0<=index<6
  if index==5:assert initial is not None and input==initial
  else:assert input==[0,1,4096,16000001,-1][index]
  assert expected==max(0,min(16000000,input)) and visible==expected and reset==16000000
  assert written==read==cleared==5+generation
  return initial
 def check_string(fields,generation,index):
  values=list(map(int,fields[1:]));assert len(values)==6
  case,position,size,length,after,first=values
  assert case==index and 0<=case<20 and position==[0,1,5,6,8][case//4] and size==[0,1,2,16][case%4]
  expected=0 if position>5 else min(5-position,size)
  if position<=5 and expected<size:expected+=1
  byte=((10 if position==5 else ord('Alpha'[position]))+generation) if expected else 0
  assert length==expected and after==position+expected and first==byte
 def check_sysctlstring(fields,generation,index):
  assert len(fields)==7
  case,mode,position,written=map(int,fields[1:5])
  assert case==index and 0<=case<12 and mode==[1,0,-1,1][case//3] and position==[0,2,8][case%3] and written==2
  expected='Z' if mode!=1 or not position else 'AlZ' if position==2 else 'Alpha'
  assert fields[5]==expected and fields[6]==chr(ord(expected[0])+generation)+expected[1:]
 def check_uuid(fields,generation,index):
  assert len(fields)==6 and int(fields[1])==index and 0<=index<8
  valid=index<4;expected=['00000000000000000000000000000000','123456789abcdef0123456789abcdef0','abcdef0123456789abcdef0123456789','ffffffffffffffffffffffffffffffff'][index] if valid else 'a5'*16
  assert int(fields[2])==(0 if valid else -22)+generation and int(fields[3])==(0 if valid else -22)
  assert fields[4]==expected
  order=[3,2,1,0,5,4,7,6,8,9,10,11,12,13,14,15] if valid else range(16)
  assert fields[5]==''.join(expected[2*i:2*i+2] for i in order)
 def check_osc(fields,generation,index):
  values=list(map(int,fields[1:]));assert len(values)==5
  case,status,a,b,unchanged=values
  assert case==index and 0<=case<8 and status==(4097 if case<4 or generation else 1)
  assert a==0x55aa55aa and b==0xa5a5a5a5 and unchanged==1
 def check_handshake(fields,generation,index):
  values=list(map(int,fields[1:]));assert len(values)==4
  case,error,a,b=values
  assert case==index and 0<=case<8 and error==(-22 if case<3 or generation else -61)
  assert a==(0x55aa55aa if case<3 or generation else 1) and b==0xa5a5a5a5
 def check_logbuf(fields,generation,index,previous):
  case,offset,length,size,unchanged=map(int,fields[1:])
  assert case==index and 0<=case<8 and size>=64 and offset==generation and length==size-generation and unchanged==1
  assert previous is None or previous==size
  return size
 def check_ratelimit(fields,generation,index):
  case,flag,interval,recent,actual,stamp,before,after,initial=map(int,fields[1:]);mask=(1<<64)-1
  assert case==index and 0<=case<24 and flag==case//12 and recent==(case%12>=8)
  assert interval==(1000000 if recent else case%12+1)
  expected=int(not recent and not(flag and generation==interval))
  assert actual==expected and initial==((before-(case%12-8))&mask if recent else 0)
  assert ((stamp-before)&mask)<=((after-before)&mask) if expected else stamp==initial
 def batch_expected(name,generation):
  if prandom_unit:return prandom_reference.total
  if ratelimit_unit:return 1
  if logbuf_unit:return generation if name=='log_buf_addr_get' else logbuf_size-generation
  if guid_unit:return 120+generation
  if uuid_unit:return 18+generation
  if string_unit:return 77+generation
  if ntp_unit:return ntp_initial+5+generation
  if loadavg_unit:return loadavg_value
  if devkmsg_unit:return 10
  if threads_unit:return thread_state+generation
  if cppc_unit:return (-19-generation)&((1<<64)-1)
  if constant_unit:return constant['base']+generation
  if sha256_unit:return (sha256_reference[2][1][0]+generation)&0xffffffff
  if cmdline:return cmdline_expected(2,generation)[name=='cmdline_find_option']
  if name in ['intlog2','intlog10']:return log_expected(3,generation)[name=='intlog10']
  return 24+generation
 for window,generation in enumerate(generations):
  prandom_cases=prandom_batches=0
  logbuf_cases=0;logbuf_size=None
  observed=0;imports_observed=0;thread_cases=0;thread_state=None;devkmsg_cases=0;loadavg_cases=0;caller_cases=0;loadavg_pending=False;loadavg_value=None;ntp_cases=0;ntp_initial=None;string_cases=0;sysctlstring_cases=0;uuid_cases=0;guid_cases=0;osc_cases=0;handshake_cases=0;guid_entries=None
  for fields in csv.reader(io.StringIO(raw('workload'+str(window)+'.stdout'))):
   if fields[0]=='case':
    if cmdline:
     index,boolean,length=map(int,fields[1:4]);assert (boolean,length,fields[4])==cmdline_expected(index,generation)
    else:
     a,b,actual,nonzero=map(int,fields[1:]);expected=(a//math.gcd(a,b))*b+generation if a and b else 0
     assert actual==expected and nonzero==(expected or b or a)
    cases+=1
   elif fields[0]=='prandom':
    assert prandom_unit
    prandom_reference.check_case(fields,generation,prandom_cases);prandom_cases+=1;cases+=1
   elif fields[0]=='prandom-batch':
    assert prandom_unit and prandom_batches==observed
    prandom_reference.check_batch(fields,observed);prandom_batches+=1
   elif fields[0]=='ratelimit':
    assert ratelimit_unit
    check_ratelimit(fields,generation,cases%24);cases+=1
   elif fields[0]=='logbuf':
    assert logbuf_unit
    logbuf_size=check_logbuf(fields,generation,logbuf_cases,logbuf_size);logbuf_cases+=1;cases+=1
   elif fields[0]=='guid-probe':
    assert guid_unit and guid_entries is None and fields==['guid-probe','3'];guid_entries=3
   elif fields[0]=='guid':
    assert guid_unit
    check_uuid(fields[:4]+[fields[5],fields[4]],generation,guid_cases);guid_cases+=1;cases+=1
   elif fields[0]=='osc':
    assert guid_unit
    check_osc(fields,generation,osc_cases);osc_cases+=1;cases+=1
   elif fields[0]=='handshake':
    assert guid_unit
    check_handshake(fields,generation,handshake_cases);handshake_cases+=1;cases+=1
   elif fields[0]=='uuid':
    assert uuid_unit
    check_uuid(fields,generation,uuid_cases);uuid_cases+=1;cases+=1
   elif fields[0]=='string':
    assert string_unit
    check_string(fields,generation,string_cases);string_cases+=1;cases+=1
   elif fields[0]=='sysctlstring':
    assert string_unit
    check_sysctlstring(fields,generation,sysctlstring_cases);sysctlstring_cases+=1;cases+=1
   elif fields[0]=='ntp-initial':
    assert ntp_unit and ntp_initial is None and int(fields[1])==5+generation
    ntp_initial=int(fields[2]);assert 0<=ntp_initial<=16000000
   elif fields[0]=='ntp':
    assert ntp_unit
    ntp_initial=check_ntp(fields,generation,ntp_cases,ntp_initial);ntp_cases+=1;cases+=1
   elif fields[0]=='loadavg':
    assert loadavg_unit
    check_loadavg(fields,generation,loadavg_cases);loadavg_cases+=1;cases+=1
   elif fields[0]=='loadavg-callers':
    assert loadavg_unit
    check_loadavg_callers(fields,generation,caller_cases);caller_cases+=1;cases+=1
   elif fields[0]=='loadavg-batch':
    assert loadavg_unit and not loadavg_pending
    loadavg_value=check_loadavg_batch(fields,generation,observed);loadavg_pending=True
   elif fields[0]=='devkmsg':
    assert devkmsg_unit
    check_devkmsg(fields,generation,devkmsg_cases);devkmsg_cases+=1;cases+=1
   elif fields[0]=='threads':
    assert threads_unit and int(fields[1])==thread_cases
    thread_state=check_threads(fields,generation,thread_state);thread_cases+=1;cases+=1
   elif fields[0]=='cppc':
    assert cppc_unit
    cpu,present,error=map(int,fields[1:4]);assert 0<=cpu<4 and present in [0,1]
    assert error==(-19-generation if present else -22) and int(fields[4],16)==0x123456789abcdef0
    cases+=1
   elif fields[0]=='import':
    assert cppc_unit and list(map(int,fields[1:3]))==[-22,-19] and int(fields[3],16)==0x123456789abcdef0
    imports_observed+=1
   elif fields[0]=='digest':
    check_digest(fields,generation);cases+=1
   elif fields[0]=='constant':
    assert constant_unit
    index,actual=map(int,fields[1:]);assert 0<=index<8 and actual==constant['base']+generation
    cases+=1
   elif fields[0]=='log':
    assert math_units
    shift,actual,decimal=map(int,fields[1:]);assert 0<=shift<32
    assert (actual,decimal)==log_expected(shift,generation)
    cases+=1
   else:
    name=symbols[0] if constant_unit and fields[1]=='entry' else fields[1]
    assert fields[0]=='cost' and name in cost_symbols
    sample,count,ns,total=map(int,fields[2:])
    expected=batch_expected(name,generation)
    if prandom_unit:assert prandom_batches==observed+1
    assert count==65536 and total==(expected if prandom_unit else ((expected*count)&((1<<64)-1))) and ns>0
    costs[(name,generation)].append(ns/count);observed+=1;calls+=count
    if loadavg_unit:assert loadavg_pending;loadavg_pending=False
  assert observed==(16 if prandom_unit or ratelimit_unit or constant_unit or sha256_unit or cppc_unit or threads_unit or devkmsg_unit or loadavg_unit or ntp_unit or string_unit or uuid_unit or guid_unit else 64 if math_units else 32)
  if guid_unit:assert guid_cases==osc_cases==handshake_cases==8 and guid_entries==3
  if logbuf_unit:assert logbuf_cases==8 and logbuf_size is not None
  if uuid_unit:assert uuid_cases==8
  if string_unit:assert string_cases==20 and sysctlstring_cases==12
  if ntp_unit:assert ntp_cases==6 and ntp_initial is not None
  if loadavg_unit:assert loadavg_cases==8 and caller_cases==8 and not loadavg_pending
  if devkmsg_unit:assert devkmsg_cases==7
  if threads_unit:assert thread_cases==6
  if cppc_unit:assert imports_observed==1
  if prandom_unit:assert prandom_cases==8 and prandom_batches==16
 assert set(generations)=={0,1,2,3,4,5}
 native=root.parent/'native/native-source'
 def native_raw(name):return gzip.decompress((native/(name+'.gz')).read_bytes()).decode()
 assert native_raw('controller.rc').strip()=='0'
 assert native_raw('clock-before').strip()==native_raw('clock-after').strip()=='tsc'
 references=defaultdict(list);native_cases=0;thread_state=None;loadavg_pending=False;loadavg_value=None;loadavg_cases=0;caller_cases=0;ntp_initial=None;string_cases=0;sysctlstring_cases=0;guid_cases=0;osc_cases=0;guid_entries=None;logbuf_size=None
 for fields in csv.reader(io.StringIO(native_raw('native-source.csv'))):
  if fields[0]=='case':
   if cmdline:
    index,boolean,length=map(int,fields[1:4]);assert (boolean,length,fields[4])==cmdline_expected(index,0)
   else:
    a,b,actual,nonzero=map(int,fields[1:]);expected=(a//math.gcd(a,b))*b if a and b else 0
    assert actual==expected and nonzero==(expected or b or a)
   native_cases+=1
  elif fields[0]=='prandom':
   assert prandom_unit
   prandom_reference.check_case(fields,0,native_cases);native_cases+=1
  elif fields[0]=='prandom-batch':
   assert prandom_unit
   prandom_reference.check_batch(fields,len(references['prandom_u32_state']))
  elif fields[0]=='ratelimit':
   assert ratelimit_unit
   check_ratelimit(fields,0,native_cases);native_cases+=1
  elif fields[0]=='logbuf':
   assert logbuf_unit
   logbuf_size=check_logbuf(fields,0,native_cases,logbuf_size);native_cases+=1
  elif fields[0]=='guid-probe':
   assert guid_unit and guid_entries is None and fields==['guid-probe','2'];guid_entries=2
  elif fields[0]=='guid':
   assert guid_unit
   check_uuid(fields[:4]+[fields[5],fields[4]],0,guid_cases);guid_cases+=1;native_cases+=1
  elif fields[0]=='osc':
   assert guid_unit
   check_osc(fields,0,osc_cases);osc_cases+=1;native_cases+=1
  elif fields[0]=='uuid':
   assert uuid_unit
   check_uuid(fields,0,native_cases);native_cases+=1
  elif fields[0]=='string':
   assert string_unit
   check_string(fields,0,string_cases);string_cases+=1;native_cases+=1
  elif fields[0]=='sysctlstring':
   assert string_unit
   check_sysctlstring(fields,0,sysctlstring_cases);sysctlstring_cases+=1;native_cases+=1
  elif fields[0]=='ntp-initial':
   assert ntp_unit and ntp_initial is None and int(fields[1])==5
   ntp_initial=int(fields[2]);assert 0<=ntp_initial<=16000000
  elif fields[0]=='ntp':
   assert ntp_unit
   ntp_initial=check_ntp(fields,0,native_cases,ntp_initial);native_cases+=1
  elif fields[0]=='loadavg':
   assert loadavg_unit
   check_loadavg(fields,0,loadavg_cases);loadavg_cases+=1;native_cases+=1
  elif fields[0]=='loadavg-callers':
   assert loadavg_unit
   check_loadavg_callers(fields,0,caller_cases);caller_cases+=1;native_cases+=1
  elif fields[0]=='loadavg-batch':
   assert loadavg_unit and not loadavg_pending
   loadavg_value=check_loadavg_batch(fields,0,len(references['get_avenrun']));loadavg_pending=True
  elif fields[0]=='devkmsg':
   assert devkmsg_unit
   check_devkmsg(fields,0,native_cases);native_cases+=1
  elif fields[0]=='threads':
   assert threads_unit and int(fields[1])==native_cases
   thread_state=check_threads(fields,0,thread_state);native_cases+=1
  elif fields[0]=='cppc':
   assert cppc_unit
   cpu,present,error=map(int,fields[1:4]);assert 0<=cpu<4 and present in [0,1]
   assert error==(-19 if present else -22) and int(fields[4],16)==0x123456789abcdef0
   native_cases+=1
  elif fields[0]=='digest':
   check_digest(fields,0);native_cases+=1
  elif fields[0]=='constant':
   assert constant_unit
   index,actual=map(int,fields[1:]);assert 0<=index<8 and actual==constant['base']
   native_cases+=1
  elif fields[0]=='log':
   assert math_units
   shift,actual,decimal=map(int,fields[1:]);assert 0<=shift<32
   assert (actual,decimal)==log_expected(shift,0)
   native_cases+=1
  else:
   name=symbols[0] if constant_unit and fields[1]=='entry' else fields[1]
   assert fields[0]=='cost' and name in cost_symbols
   sample,count,ns,total=map(int,fields[2:])
   expected=batch_expected(name,0)
   assert count==65536 and total==(expected if prandom_unit else ((expected*count)&((1<<64)-1))) and ns>0
   references[name].append(ns/count)
   if loadavg_unit:assert loadavg_pending;loadavg_pending=False
 assert native_cases==(24 if ratelimit_unit else 16 if guid_unit else 32 if string_unit else 6 if ntp_unit else 16 if loadavg_unit else 7 if devkmsg_unit else 6 if threads_unit else 11 if cmdline else 40 if math_units else 8) and all(len(references[name])==16 for name in cost_symbols)
 if guid_unit:assert guid_cases==osc_cases==8 and guid_entries==2
 rows=[]
 def add(metric,value,unit,scope):rows.append([metric,value,unit,scope])
 add('canonical_image_functions',20965,'functions','fixed denominator; current test is a '+str(len(symbols))+'-entry cut')
 add('native_originals_relinked',len(baseline),'functions',', '.join(symbols)+'; actual Linux source, not fixture entries')
 if cmdline:add('inline_only_functions_relinked',1,'functions','myisspace has no LLVM definition or native body; both containing parsers switch together')
 add('whole_image_relinkable','','functions','unmeasured outside this executed source unit')
 add('changed_source_functions',len(source_names),'functions',', '.join(source_names)+' source expressions; every containing entry rebuilt automatically')
 if prandom_unit:
  add('original_prng_state_cases',cases,'cases','Linux known-answer vectors and all four post-call state words match the separate unmodified-native boot')
  add('original_prng_batch_states',16*len(generations),'batches','nonzero seeded streams; final state and generation-corrected checksums match the separate native boot')
 if ratelimit_unit:
  imports=list(csv.reader(io.StringIO(raw('native-imports.csv'))))
  assert len(imports)==1 and imports[0][0:2]==['printk_console_no_auto_verbose','__ebpfos_native_import_printk_console_no_auto_verbose']
  assert imports[0][2]==imports[0][3] and int(imports[0][2],16)>0
  add('original_boolean_storage_cases',cases,'cases','real module-parameter writes control the original Boolean; caller timestamp is preserved on refusal and updated from original jiffies on success')
 if logbuf_unit:
  imports=list(csv.reader(io.StringIO(raw('native-imports.csv'))))
  expected={name:'__ebpfos_native_import_'+name for name in ['log_buf','log_buf_len']}
  assert len(imports)==2 and {r[0]:r[1] for r in imports}==expected
  assert all(r[2]==r[3] and int(r[2],16)>0 for r in imports)
  add('original_pointer_storage_cases',cases,'cases','returned pointer offset and length use original cells across both entries, every generation and restoration; no private buffer copy')
 if guid_unit:
  imports=list(csv.reader(io.StringIO(raw('native-imports.csv'))))
  expected={name:'__ebpfos_native_import_'+name for name in ['guid_index','__uuid_parse','acpi_eval_osc']}
  assert len(imports)==3 and {r[0]:r[1] for r in imports}==expected
  assert all(r[2]==r[3] and int(r[2],16)>0 for r in imports)
  add('inline_caller_checks',16*len(generations),'calls','public acpi_run_osc and full-C-ABI private acpi_osc_handshake execute changed parser through their own generation')
  add('original_baseline_entries',2,'entries','only public original C ABIs; original private handshake is specialized; all three entries tested in prepared-image generation0')
  add('translation_units_per_generation',2,'translation units','lib/uuid.c and drivers/acpi/bus.c; complete computed source unit')
 if uuid_unit:
  imports=list(csv.reader(io.StringIO(raw('native-imports.csv'))))
  expected={name:'__ebpfos_native_import_'+name for name in ['uuid_index','__uuid_parse']}
  assert len(imports)==2 and {r[0]:r[1] for r in imports}==expected
  assert all(r[2]==r[3] and int(r[2],16)>0 for r in imports)
  add('original_read_only_table_cases',cases,'cases','original UUID index and private helper; unchanged GUID parser and independent expected bytes')
 if string_unit:
  units=json.loads(gzip.decompress((root.parent/'units/units.json.gz').read_bytes()))
  inline,=[r for r in units if r['source_name']=='_proc_do_string']
  assert inline['origin']=='dwarf_inline' and not inline['native_definitions'] and inline['symbols']==symbols
  imports=list(csv.reader(io.StringIO(raw('native-imports.csv'))))
  expected={name:'__ebpfos_native_import_'+name for name in ['proc_first_pos_non_zero_ignore','sysctl_writes_strict']}
  assert len(imports)==2 and {r[0]:r[1] for r in imports}==expected
  assert all(r[2]==r[3] and int(r[2],16)>0 for r in imports)
  assert string_cases==20 and sysctlstring_cases==12
  add('inline_only_source_units_relinked',1,'source units','original _proc_do_string has no emitted entry; containing proc_dostring switches automatically')
  add('original_enum_state_checks',12*len(generations),'cases','real sysctl write modes and original enum observations; independent uname sees original stored hostname')
 if cppc_unit:
  imports=list(csv.reader(io.StringIO(raw('native-imports.csv'))))
  assert len(imports)==1 and imports[0][:2]==['cppc_get_reg_val','__ebpfos_native_import_cppc_get_reg_val']
  assert imports[0][2]==imports[0][3] and int(imports[0][2],16)>0
  add('original_private_callee_checks',2*len(generations),'calls','unchanged private callee still returns EINVAL/ENODEV with original per-CPU storage across every window')
 if threads_unit:
  imports=list(csv.reader(io.StringIO(raw('native-imports.csv'))))
  assert len(imports)==1 and imports[0][:2]==['max_threads','__ebpfos_native_import_max_threads']
  assert imports[0][2]==imports[0][3] and int(imports[0][2],16)>0
  add('original_private_scalar_checks',cases,'cases','native sysctl reads/writes and direct original-storage observations; every window restores its initial value')
 if ntp_unit:
  imports=list(csv.reader(io.StringIO(raw('native-imports.csv'))))
  assert len(imports)==1 and imports[0][:2]==['tk_ntp_data','__ebpfos_native_import_tk_ntp_data']
  assert imports[0][2]==imports[0][3] and int(imports[0][2],16)>0
  add('original_native_record_reset_checks',cases,'calls','unchanged native ntp_clear resets original record; changed adjtimex observes that reset after each real syscall write')
 if loadavg_unit:
  assert loadavg_cases==8 and caller_cases==8 and not loadavg_pending
  imports=list(csv.reader(io.StringIO(raw('native-imports.csv'))))
  assert len(imports)==1 and imports[0][:2]==['avenrun','__ebpfos_native_import_avenrun']
  assert imports[0][2]==imports[0][3] and int(imports[0][2],16)>0
  add('original_array_element_checks',3*8*len(generations),'elements','diagnostic updates restored inside stop_machine; eight boundary cases per journal window')
  add('real_inline_caller_checks',2*8*len(generations),'calls','actual sysinfo and /proc/loadavg match stable original-array snapshots; both containing entries switch with getter')
  add('translation_units_per_generation',3,'translation units','getter from scheduler utility recipe plus original kernel/sys.c and fs/proc/loadavg.c')
 if devkmsg_unit:
  imports=list(csv.reader(io.StringIO(raw('native-imports.csv'))))
  expected={name:'__ebpfos_native_import_'+name for name in ['__control_devkmsg','devkmsg_log','devkmsg_log_str']}
  assert len(imports)==3 and {row[0]:row[1] for row in imports}==expected
  assert all(row[2]==row[3] and int(row[2],16)>0 for row in imports)
  add('original_shared_array_cases',cases,'cases','real sysctl writes/readbacks; invalid writes restore original string and read-mostly flag storage across every native generation')
 if math_units:add('translation_units_per_generation',2,'translation units','full lib/math/lcm.c and lib/math/int_log.c; separate saved compiler recipes')
 if math_units or guid_unit:
  for name,reason in [('rt_missing_unit','incomplete native generation'),('rt_duplicate_unit','duplicate source definition')]:
   failure=gzip.decompress((root.parent/('build-'+name+'.log.gz')).read_bytes()).decode()
   metadata,diagnostic=failure.split('\n',1)
   assert json.loads(metadata)['rc']!=0 and reason in diagnostic
  add('native_build_refusals',2,'refusals','omitted translation unit and duplicate translation unit; no module or manifest published')
 add('native_source_generations',5,'generations','source changes compiled by saved Kbuild recipe; trusted ordinary modules')
 add('source_unit_switches',len(switches),'transactions','includes publication, rollback and paired stop-machine controls; all restored')
 add('source_modules_unloaded',len(unloads),'modules','only after journal retirement; RCU-tasks plus reliable stack checks')
 add('entry_bytes_checked',len(checks),'entries','direct JMP targets and exact original restorations')
 add('behavior_cases',cases,'cases','independent '+('caller ratelimit and original console policy Boolean' if ratelimit_unit else 'printk-buffer/original-pointer-cell and length' if logbuf_unit else 'GUID bytes, unchanged UUID parser and both ACPI inline callers' if guid_unit else 'UUID bytes and unchanged native GUID parser' if uuid_unit else 'sysctl-string/shared-enum and uname' if string_unit else 'adjtimex/shared-record and original-native reset' if ntp_unit else 'load-average/shared-array and real syscall/proc callers' if loadavg_unit else 'printk-sysctl/shared-array' if devkmsg_unit else 'sysctl/shared-data' if threads_unit else 'token' if cmdline else 'OpenSSL SHA256_Transform' if sha256_unit else 'errno/output' if cppc_unit else 'arithmetic')+' oracle covers all original entries and all generations')
 add('benchmark_calls',calls,'calls','volatile imported function pointers prevent const-call hoisting')
 initial=[int(r['end_ns'])-int(r['begin_ns']) for r in operations if r['step'].startswith('switch-')]
 add('unit_switch_p50',statistics.median(initial),'ns',str(len(symbols))+' original Linux entries; atomic source-unit publication and restoration')
 for mode in [0,1]:
  values=[int(r['end_ns'])-int(r['begin_ns']) for r in operations if r['step']=='scale-module' and int(r['extra_stop_machine'])==mode]
  assert len(values)==48
  label='with_extra_stop_machine' if mode else 'without_extra_stop_machine'
  add('unit_switch_p50_'+label,statistics.median(values),'ns','same '+str(len(symbols))+' Linux entries; alternating control order')
 for (name,generation),values in sorted(costs.items()):
  add(name+'_call_p50_generation_'+str(generation),statistics.median(values),'ns/call','median native batch mean; probe indirect call and loop'+(' and caller XOR' if prandom_unit else '')+' included; generation zero has reserved entry space')
 for name,values in sorted(references.items()):
  add(name+'_unmodified_native_reference',statistics.median(values),'ns/call','separate original-source boot before entry reservation; same native probe; not isolated branch cost')
 if large_csv:
  for row in csv.DictReader(Path(large_csv).open()):
   if row['metric'] in ['transaction_functions','journal_switches','switch_p50','switch_max','call_p50_generation_0','call_p50_generation_1','call_p50_generation_2']:
    add('prior_large_fixture_'+row['metric'],row['value'],row['unit'],'separate earlier 1024-entry fixture: '+row['scope'])
 if task_csv:
  for row in csv.DictReader(Path(task_csv).open()):
   if row['metric'] in ['automatic_task_revocations','retired_program_ids','held_module_unload_errno','module_unload_attempts']:
    add('task_retirement_regression_'+row['metric'],row['value'],row['unit'],'separate RT task-view regression on the corrected image: '+row['scope'])
 with Path(csv_path).open('w') as stream:
  writer=csv.writer(stream,lineterminator='\n');writer.writerow(['metric','value','unit','scope']);writer.writerows(rows)
 print(json.dumps(dict(originals=len(baseline),generations=appended,cases=cases,calls=calls,switch_p50_ns=statistics.median(initial),cost_p50_ns={str(k):statistics.median(v) for k,v in costs.items()})))


def units_report(raw_directory,refusal_directory,csv_path,host_controls):
 """Source-unit preflight plus real publication, rollback and native call cost."""
 root=Path(raw_directory)
 def raw(name):return gzip.decompress((root/'native-link'/(name+'.gz')).read_bytes()).decode()
 assert raw('controller.rc').strip()=='0'
 assert raw('clock-before').strip()==raw('clock-after').strip()=='tsc'
 plan=json.loads(gzip.decompress((root/'unit.json.gz').read_bytes()))
 assert plan['status']=='prepared' and not plan['refusals']
 operations=list(csv.DictReader(io.StringIO(raw('transactions.csv'))))
 checks=list(csv.DictReader(io.StringIO(raw('entry-bytes.csv'))))
 baseline={r['function']:r['actual'] for r in checks if int(r['round'])==-1}
 assert set(baseline)==set(plan['symbols'])
 for row in checks:
  assert int(row['matched'])==1
  if not int(row['generation']):assert row['actual']==baseline[row['function']]
  else:
   code=bytes.fromhex(row['actual']);assert code[0]==0xe9
   assert int(row['site'],16)+5+int.from_bytes(code[1:],'little',signed=True)==int(row['expected_target'],16)
 switches=[r for r in operations if r['step'].startswith('switch-')]
 assert switches and all(int(r['result'])==0 for r in switches)
 assert int(switches[-1]['state'])==0
 assert [int(r['result']) for r in operations if r['step']=='invalid-last-member']==[-91]
 assert all(int(r['result'])==-116 and int(r['state'])==1 for r in operations if r['step']=='stale-from')
 assert [int(r['result']) for r in operations if r['step']=='close']==[0]
 receipts=[json.loads(line) for line in raw('workloads.jsonl').splitlines()]
 assert len(receipts)==len(switches)+1 and all(not r.get('errno') for r in receipts)
 costs=defaultdict(list)
 for generation,count,sample,calls,ns in csv.reader(io.StringIO(raw('native-cost.csv'))):
  assert int(count)==len(baseline) and int(calls)==int(count)*256
  costs[int(generation)].append(int(ns)/int(calls))
 assert set(costs)=={0,1,2}
 refused=Path(refusal_directory)/'native-link'
 refusal=list(csv.DictReader(io.StringIO(gzip.decompress((refused/'transactions.csv.gz').read_bytes()).decode())))
 assert [int(r['result']) for r in refusal if r['step']=='prepare']==[0]
 preflight=[r for r in refusal if r['step']=='unit-atomic-preflight']
 assert len(preflight)==1 and int(preflight[0]['result'])==-95 and int(preflight[0]['state'])==0
 assert not any(r['step'].startswith('switch-') for r in refusal)
 rows=[]
 def add(metric,value,unit,scope):rows.append([metric,value,unit,scope])
 add('canonical_image_functions',20965,'functions','fixed original-kernel denominator; fixture excluded')
 add('source_units_prepared',14918,'functions','prior canonical source inventory; preparation only')
 add('whole_image_relinkable','','functions','unmeasured; complete private bindings and patchable inline containers remain open')
 add('host_controls',host_controls,'controls','real LLVM inline change rebuilds both containing entries; incomplete initial and appended native manifests refuse')
 add('transaction_functions',len(baseline),'functions','native fixture; complete computed entry union')
 add('journal_switches',len(switches),'transactions','all atomic; final original bytes restored')
 add('entry_bytes_checked',len(checks),'entries','decoded direct jumps and exact baseline restorations')
 add('workload_receipts',len(receipts),'receipts','all supervised workloads successful')
 durations=[int(r['end_ns'])-int(r['begin_ns']) for r in switches]
 add('switch_p50',statistics.median(durations),'ns','kernel elapsed; stock batched text update, no extra stop_machine')
 add('switch_max',max(durations),'ns','observed sample maximum')
 for generation,values in sorted(costs.items()):
  add('call_p50_generation_'+str(generation),statistics.median(values),'ns/call','batch mean includes indirect fixture dispatch and code placement; no isolated entry-cost claim')
  add('call_batches_generation_'+str(generation),len(values),'batches','262144 calls per batch')
 add('multi_entry_ftrace_refusal',1,'transactions','native module loaded and journal prepared; EOPNOTSUPP before any unit publication')
 with Path(csv_path).open('w') as stream:
  writer=csv.writer(stream,lineterminator='\n');writer.writerow(['metric','value','unit','scope']);writer.writerows(rows)
 print(json.dumps(dict(functions=len(baseline),switches=len(switches),switch_p50_ns=statistics.median(durations),call_p50_ns={k:statistics.median(v) for k,v in costs.items()})))


def generations_report(raw_directory,csv_path):
 """Check and extract native journal generations using retained RT output."""
 def raw(name):return gzip.decompress((Path(raw_directory)/'native-link'/(name+'.gz')).read_bytes()).decode()
 assert raw('controller.rc').strip()=='0'
 assert raw('clock-before').strip()==raw('clock-after').strip()=='tsc'
 operations=list(csv.DictReader(io.StringIO(raw('transactions.csv'))))
 assert all(int(r['result'])==0 for r in operations if r['step'].startswith(('switch-','scale-','generation-','leave-','restore-','unload-','retire-rt_')))
 appended=[r for r in operations if r['step'].startswith('append-')]
 ids=[int(r['result']) for r in appended];assert ids==list(range(3,3+len(ids))) and len(ids)>=3
 assert [int(r['result']) for r in operations if r['step']=='retire-active']==[-16]
 assert [int(r['result']) for r in operations if r['step']=='retire-sleeping'] in ([-16],[-98])
 assert [int(r['result']) for r in operations if r['step']=='invalid-module-final-member']==[-91]
 assert all(int(r['result'])==-116 and int(r['state'])==0 for r in operations if r['step']=='retired-id')
 bytes=list(csv.DictReader(io.StringIO(raw('entry-bytes.csv'))))
 baseline={r['site']:r['actual'] for r in bytes if r['round']=='-1'}
 assert len(baseline)==int(operations[0]['count'])
 for r in bytes:
  data=bytearray.fromhex(r['actual'])
  assert int(r['matched'])==1
  if not int(r['generation']):assert r['actual']==baseline[r['site']]
  else:
   assert data[0]==0xe9
   target=int(r['site'],16)+5+int.from_bytes(data[1:],'little',signed=True)
   assert target==int(r['expected_target'],16)
 receipts=[json.loads(line) for line in raw('workloads.jsonl').splitlines()]
 assert receipts and all(not r.get('errno') for r in receipts)
 hold=raw('module-held.stdout');assert 'result,11255812,expected,11255812' in hold
 costs=defaultdict(list)
 for r in csv.reader(io.StringIO(raw('native-cost.csv'))):
  generation,count,sample,calls,ns=map(int,r);assert calls==count*256;costs[generation].append(ns/calls)
 assert set(costs)=={0,1,2,*ids}
 def percentile(values,p):
  values=sorted(values);return values[min(len(values)-1,math.ceil(p*len(values))-1)]
 rows=[]
 def add(metric,value,unit,scope):rows.append([metric,value,unit,scope])
 add('canonical_image_functions',20965,'functions','fixed canonical image; previous source-unit report')
 add('source_units_prepared',14918,'functions','preparation only; not runtime relinkability')
 add('whole_image_relinkable','','functions','unmeasured; fixture functions excluded')
 add('transaction_functions',len(baseline),'functions','native fixture; one entry journal')
 add('module_generations',len(ids),'generations','ordinary finit_module; trusted native code')
 add('journal_generations',2+len(ids),'generations','immutable logical IDs; initial two plus modules')
 add('module_unloads',sum(r['step'].startswith('unload-') for r in operations),'modules','delete_module succeeds only after retirement')
 add('pinned_unload_refusals',sum(r['step'].startswith('pinned-') and int(r['result'])==-11 for r in operations),'refusals','prepared journal owns module references')
 add('active_retirement_refusal',1,'refusals','EBUSY; no code or journal change')
 add('sleeping_retirement_refusal',1,'refusals','stack refusal after RCU grace periods; held module frame')
 sleeping_errno=next(int(r['result']) for r in operations if r['step']=='retire-sleeping')
 add('sleeping_retirement_errno',sleeping_errno,'errno','specific retiring frame' if sleeping_errno==-98 else 'refusal while frame held; generic EBUSY cause unresolved')
 add('retired_generation_refusals',sum(r['step']=='retired-id' for r in operations),'refusals','ESTALE after unload')
 add('invalid_module_final_member',1,'refusals','EPROTOTYPE; no ID consumed; no partial append')
 for step,label,expected in [('module-base-function-id','module_base_btf_refusal',-91),('partial-module-unit','partial_module_unit_refusal',-22)]:
  found=[r for r in operations if r['step']==step]
  if found:
   assert len(found)==1 and int(found[0]['result'])==expected and int(found[0]['state'])==0
   add(label,1,'refusals','no ID consumed; no text or journal change')
 attempts=[r for r in operations if r['step'].startswith('retire-attempt-')]
 add('retirement_attempts',len(attempts),'attempts','includes refused attempts; never hides retries')
 successful=[int(r['end_ns'])-int(r['begin_ns']) for r in attempts if not int(r['result'])]
 if successful:add('retirement_p50',statistics.median(successful),'ns','native ioctl elapsed when used; RCU and stack checks included')
 add('entry_bytes_checked',len(bytes),'entries','independently decoded JMP or exact original bytes')
 add('workload_receipts',len(receipts),'receipts','RT supervised processes; all errno zero')
 for mode in [0,1]:
  times=[int(r['end_ns'])-int(r['begin_ns']) for r in operations if r['step']=='scale-module' and int(r['extra_stop_machine'])==mode]
  assert times and len(times)==sum(r['step']=='scale-module' for r in operations)//2
  label='with_extra_stop_machine' if mode else 'without_extra_stop_machine'
  add('switch_samples_'+label,len(times),'transactions','same '+str(len(baseline))+' entries; alternating control order')
  for name,value in [('p50',statistics.median(times)),('p99',percentile(times,.99))]:add('switch_'+name+'_'+label,value,'ns','kernel elapsed; includes text patch CPU synchronization')
 for generation,values in sorted(costs.items()):
  add('call_batches_generation_'+str(generation),len(values),'batches',str(len(baseline)*256)+' calls per batch; no per-call observer')
  add('call_p50_generation_'+str(generation),statistics.median(values),'ns/call','amortized batch mean; indirect caller loop included')
 with Path(csv_path).open('w') as out:
  writer=csv.writer(out,lineterminator='\n');writer.writerow(['metric','value','unit','scope']);writer.writerows(rows)
 print(json.dumps(dict(byte_checks=len(bytes),module_generations=ids,workload_receipts=len(receipts),cost_p50={k:statistics.median(v) for k,v in costs.items()})))

if __name__=='__main__':main()
