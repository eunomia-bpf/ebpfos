#!/usr/bin/env python3
"""Classify saved open-census stops; never assert facts or issue verifier loads."""
from pathlib import Path
from collections import Counter,defaultdict
import argparse,csv,gzip,io,json,re,subprocess,sys,time,traceback,tarfile,os
from functools import lru_cache
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from report import cause,owner
from verifier_diagnostics import classify
from module_readiness import table_parts
from publication import locked,submit_locked
OUT=ROOT/'docs/history/wk-runs/wk-open-image-hint-triage-20261017'
GROUPS=('hint-able','not hint-able','unknown')
PRODUCER_FIELDS=('producer_register','producer_state','producer_instruction','producer_native_call','producer_source','producer_kind','producer_detail')

def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def report_out(raw):
 return OUT if Path(raw).name=='wk-open-image-20261017T055349Z'else ROOT/'docs/history/wk-runs'/(Path(raw).name+'-hint-triage')

def historical_links(text,out):
 # These are dated controls of the original reader, not results of the new epoch.
 for name in ['semantic-normalization-readback.csv','semantic-normalization.csv','producer-triage-readback.csv','initial-readback.csv']:
  if not(out/name).exists():text=text.replace(']('+name+')',']('+os.path.relpath(OUT/name,out)+')')
 return text
def csv_rows(p):
 with p.open()as f:return list(csv.DictReader(f))
def write(p,rows,fields=None):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w')as f:
  q=csv.DictWriter(f,fieldnames=fields or list(rows[0]),lineterminator='\n');q.writeheader();q.writerows(rows)
 assert p.stat().st_size<=1000000,p

def decision(message,category=''):
 """A fact obligation is conditional; unsupported operations stay separate."""
 s=message.lower()
 def d(group,lane,fact,why):return dict(group=group,lane=lane,fact=fact,reason=why)
 H=lambda lane,fact,why:d(GROUPS[0],lane,fact,why)
 N=lambda lane,why:d(GROUPS[1],lane,'',why)
 U=lambda lane,why:d(GROUPS[2],lane,'',why)
 if not s or s.startswith('no terminating verifier diagnostic')or category.startswith('no_diagnostic'):
  return U('V','No terminating diagnostic; recover the saved receipt before inferring a repair')
 if 'caller passes invalid args' in s:return U('V','Generic caller-contract refusal does not identify the missing fact or ABI defect')
 if 'size cannot be determined' in s:return N('P','Incomplete/opaque/function native prototype has no checked extent; field bounds do not complete that binding')
 if 'must point to scalar, or struct with scalar' in s:
  if re.search(r'pointer type (?:unknown|ptr|func_proto|fwd)\b',s):
   return N('P','Opaque/pointer-to-pointer native pointee requires a checked boundary ABI, not a nominal field hint')
  return U('V','Need actual argument producer: a typed incoming object may use a fact; stack construction/transport may require ABI work')
 if 'fixed memory cannot erase typed write authority'in s:return N('P','Fixed-memory native contract erases typed writes; requires a typed boundary contract')
 if 'unreleased reference'in s:return N('U','Reference release/cleanup protocol is missing, not an object annotation')
 if 'untrusted or expired'in s:return U('U','Distinguish lost provenance from a genuinely expired value; a hint cannot revive an expired pointer')
 if 'incompatible btf pointee'in s:return U('U','Distinguish erased source pointee information from an actually incompatible store')
 if 'invalid combination of tags'in s:return N('P','Contradictory native argument-contract tags require binding repair')
 if category.startswith(('codegen','assembly','component_link','native-boundary','native-reconcile'))or re.search(r'unimplemented opcode|unsupported .*abi|bpf stack limit|component unit (?:source type|abi) mismatch',s):
  return N('P'if category.startswith(('assembly','native'))else'U','Compiler/ABI/code-shape failure, not a field/type fact')
 if 'arg#'in s and 'type 'in s and 'not supported'in s:return N('P','Unsupported native parameter ABI')
 if 'kernel function 'in s and 'expected pointer to struct'in s:return U('V','Need actual argument producer to distinguish a missing typed-object fact from an incompatible native argument')
 if 'kernel function 'in s and 'pointer type'in s:return N('P','Native boundary requires a supported actual pointee/argument representation')
 if 'type=map_value expected=ptr_'in s:return N('V','Map storage is not the required kernel-object argument; repair transport/ABI')
 if 'expected=fp'in s:
  return N('P/V','fp means a frame pointer, not a function pointer; repair checked native/frame argument transport')
 if 'expected pointer to func'in s or category in {'unresolved_indirect_call','global_linkage'}:
  return N('SC','Callback/indirect target and calling convention need checked dispatch/linkage')
 if category in {'return_abi','btf_prototype'}and ('not a scalar'in s or 'type struct'in s or 'type union'in s or 'return type'in s):
  return N('V','Unsupported result/aggregate calling convention')
 if category in {'unresolved_symbol','attachment','native_catalog','koperation_registration','elf_section'}or re.search(r'failed to (?:find btf|resolve)|undefined symbol|unresolved extern|unit abi mismatch|unrecognized extern|failed to alloc map',s):
  return N('RT'if category=='attachment'else'P','Missing native entry/binding or object/map setup')
 if category in {'verifier_limit','loop_bound','call_structure','instruction','register_initialization'}:
  return N('SC'if category=='call_structure'else'U','Code shape, control flow, initialization or verifier work limit')
 if category in {'program_context','lock_state'}and re.search(r'lock-ed region|sleepable|non-sleepable|terminal effect|unmatched unlock|lock balance|requires rcu critical section protection',s):
  return N('P','Execution-context/locking/lifetime protocol requires compositional boundary work')
 if category=='stack'and not'unbounded'in s:return N('U','Stack representation/initialization requires code shape or ABI repair')
 if 'invalid variable offset'in s or 'invalid negative access'in s or re.search(r'variable \S+ access .*disallowed|negative offset .*disallowed',s):
  return N('U','Current typed-pointer operation forbids symbolic/negative offsets; a finite range alone does not change its shape')
 if 'cannot access ptr member'in s:return N('U','Partial/interior typed-pointer member access needs a legal representation/operation')
 if 'access beyond struct 'in s:return N('U','A fixed BTF subobject cannot be enlarged by a hint; recover the real containing-object representation')
 if 'immediate is not a nullable null pointer'in s:return N('U','A non-NULL immediate cannot become a valid typed pointer by a hint')
 if re.search(r'bitwise operator|pointer \|= pointer|pointer arithmetic with|tried to subtract pointer from scalar|same insn cannot be used with different pointers|invalid size of register spill',s):
  return N('U','Unsupported pointer operation or merged instruction representation')
 if 'must be referenced or trusted'in s:return H('U','trust/lifetime','A proved live trusted/referenced object can discharge this check')
 if 'field authority'in s:return H('U','write authority','Needs proved writer/field ownership; a declaration alone grants no authority')
 if 'destination is not writable'in s or 'cannot write into rdonly'in s or 'write into map forbidden'in s:
  return H('U','write authority','Needs proved write ownership/permissions; genuinely read-only objects must still refuse')
 if 'stored value is not a btf pointer'in s:return H('U','typed object','Needs a proved typed stored value with its real lifetime')
 if 'null'in s and re.search(r'invalid mem access|pointer arithmetic|possibly null|non-null|nonnull|nullable value',s):
  return H('V','NULL','A proved/checked valid non-NULL phase can discharge this stop; intentional NULL calls must remain')
 if re.search(r"invalid mem access 'scalar'|type=untrusted_ptr.*expected=ptr_|type=percpu_untrusted_ptr.*expected=percpu_ptr_",s):
  return H('U','typed object/trust','Needs actual typed pointer provenance preserved from the field/object, not a scalar cast')
 if category in {'memory_bounds','offset_bounds','memory_alignment'}or re.search(r'unbounded|exceeds declared maximum|misaligned access',s):
  return H('V','bound/extent/alignment','A proved source range, allocation extent or alignment can discharge this check')
 if re.search(r'math between \S+ pointer and .*not allowed',s):return N('U','Unsupported pointer arithmetic requires legal code shape')
 if category=='return_abi':return N('V','Unsupported result calling convention')
 if 'libbpf:'in s:return U('P','Unclassified loader setup failure; inspect object and full saved loader record')
 return U('V','Saved stop does not distinguish a missing fact from unsupported representation; needs triage')

def normalized(message,category):
 message=re.sub(r'kernel function \S+(?= args#)','kernel function <symbol>',message)
 message=re.sub(r'\barg\d+\b','arg#',message)
 # Old parsers sometimes chose lock_state from a symbol/type's spelling.
 # Rank the actual operation, not that incidental diagnostic category.
 if message.startswith('kernel function ')and'args#'in message:category='native_argument'
 elif 'cannot access ptr member'in message:category='pointer_member_access'
 elif re.search(r'invalid (?:variable offset|negative access):',message):category='typed_pointer_offset'
 r=dict(compiled=True,compiler_stage='compiled',verifier_class=category,verification='verifier_failure',verifier_message=message)
 label=cause(r)
 # Symbol/type names are breakdowns, not distinct failure mechanisms.
 label=re.sub(r'kernel function \S+ args##','kernel function <symbol> args##',label)
 label=re.sub(r'access beyond the end of member \S+ \(mend:#\) in struct \S+','access beyond the end of member <field> (mend:#) in struct <type>',label)
 label=re.sub(r'cannot access ptr member \S+ with moff # in struct \S+','cannot access ptr member <field> with moff # in struct <type>',label)
 if 'must point to scalar, or struct with scalar'in message:
  match=re.search(r'pointer type (\S+)',message)
  label+=' [pointee '+(match[1]if match else'unknown')+']'
 if 'size cannot be determined'in message:
  match=re.search(r"reference type\('([^ ]+)",message)
  label+=' [pointee '+(match[1]if match else'unknown')+']'
 return label

def stack_argument(message,log):
 """Require the actual failing call and its last argument write, not a listing."""
 match=re.fullmatch(r'arg#(\d+) pointer type STRUCT .* must point to scalar, or struct with scalar',message)
 if not match or message not in log:return None
 prefix=log[:log.rfind(message)];start=prefix.rfind('\nValidating ')
 if start<0:return None
 instructions=list(re.finditer(r'^\s*(\d+): \(([0-9a-f]{2})\) (.*)$',prefix[start:],re.M))
 if not instructions or not instructions[-1][3].startswith('call '):return None
 register='R'+str(int(match[1])+1);writes=[]
 for i,line in enumerate(instructions[:-1]):
  if re.match(r'[rw]'+register[1:]+r'\b',line[3]):writes.append((i,line))
 if not writes:return None
 index,last=writes[-1]
 state=re.search(r'\b'+register+r'=(fp(?:0)?(?:[+-]\d+)?)\b',last[3].partition(';')[2])
 if not state or any(line[3].startswith('call ')for line in instructions[index+1:-1]):return None
 return dict(producer_register=register,producer_state=state[1],producer_instruction=int(last[1]),producer_native_call=instructions[-1][3].partition(';')[0].strip())

def null_argument(message,log):
 """Distinguish an actual literal NULL from a possibly-null incoming value."""
 match=re.fullmatch(r'Possibly NULL pointer passed to trusted arg(\d+)',message)
 if not match or message not in log:return None
 prefix=log[:log.rfind(message)];start=prefix.rfind('\nValidating ')
 if start<0:return None
 instructions=list(re.finditer(r'^\s*(\d+): \(([0-9a-f]{2})\) (.*)$',prefix[start:],re.M))
 if not instructions or not re.fullmatch(r'call \S+#\d+',instructions[-1][3]):return None
 number=str(int(match[1])+1);register='R'+number
 writes=[(i,line)for i,line in enumerate(instructions[:-1])if re.match(r'[rw]'+number+r'\b',line[3])]
 if not writes:return None
 index,last=writes[-1]
 if last[2]not in {'b7','b4'}or not re.fullmatch(r'[rw]'+number+r' = 0\s*;.*\b'+register+r'=0(?:\s.*)?',last[3]):return None
 if any(line[3].startswith('call ')for line in instructions[index+1:-1]):return None
 return dict(producer_kind='literal_null',producer_register=register,producer_state='0',producer_instruction=int(last[1]),producer_native_call=instructions[-1][3],producer_detail='Actual immediate zero reaches the failing native trusted-pointer argument')

def caller_argument(message,log):
 """Keep the immediate checked-call explanation, never a prototype preamble.

 A generic caller refusal is not an independently verified original body.
 The verbose trace must end at an actual BPF call and the detail must be
 immediately adjacent to the saved terminal message. Unknown type matches
 remain unknown; selecting a type from its spelling would invent a fact.
 """
 if not message.startswith('Caller passes invalid args') or message not in log:return None
 prefix=log[:log.rfind(message)].rstrip();lines=prefix.splitlines()
 if not lines:return None
 detail=lines[-1];start=prefix.rfind('\n0: R1=ctx()')
 if start<0:return None
 instructions=list(re.finditer(r'^\s*(\d+): \(([0-9a-f]{2})\) (.*)$',prefix[start:],re.M))
 if not instructions or not re.match(r'call pc[+-]\d+\s*$',instructions[-1][3]):return None
 if not (re.fullmatch(r'arg#\d+ (?:expects a user address value|requires BTF object offset \d+|has incompatible address space)',detail)
         or re.fullmatch(r"R\d+ min value is negative, either use unsigned or 'var &= const'",detail)
         or detail=='eBPFOS component context range crosses a forbidden or differently-permissioned region'
         or re.fullmatch(r'Global function \S+\(\) with \d+ > \d+ args\. Buggy compiler\.',detail)
         or re.fullmatch(r"arg#\d+ reference type\('[^']+'\) (?:is ambiguous|candidate matching error: -\d+)",detail)):
  return None
 return dict(producer_kind='caller_contract',producer_detail=detail,producer_instruction=int(instructions[-1][1]),producer_native_call=instructions[-1][3])

def caller_choice(detail):
 if re.search(r'expects a user address value|requires BTF object offset|has incompatible address space',detail):
  return dict(group='not hint-able',lane='WK/V',fact='',reason='Actual load-test caller supplies an incompatible address/object representation; repair the caller/entry composition, not a field fact. Original body remains unchecked')
 if 'Buggy compiler.'in detail:
  return dict(group='not hint-able',lane='U',fact='',reason='Global signature exceeds the BPF argument ABI; original body remains unchecked')
 if 'min value is negative'in detail:
  return dict(group='hint-able',lane='V',fact='bound',reason='Checked caller needs a proved nonnegative scalar range; this is a load-driver obligation, not evidence about later original-body stops')
 if 'differently-permissioned region'in detail:
  return dict(group='hint-able',lane='U',fact='write authority',reason='Checked caller needs a proved compatible context extent/permission region; original-body checks remain censored')
 return dict(group='unknown',lane='V',fact='',reason='Actual caller reports ambiguous/mismatched BTF candidates; inspect full types and producer before choosing fact inference versus representation repair')

def caller_cause(detail):
 if 'expects a user address value'in detail:return 'caller_contract: incompatible user-address representation'
 if 'requires BTF object offset'in detail:return 'caller_contract: BTF object/offset requirement not met'
 if 'has incompatible address space'in detail:return 'caller_contract: incompatible address space'
 if 'Buggy compiler.'in detail:return 'caller_contract: global signature exceeds argument ABI'
 if 'min value is negative'in detail:return 'caller_contract: nonnegative scalar bound missing'
 if 'differently-permissioned region'in detail:return 'caller_contract: context range crosses permission region'
 if 'is ambiguous'in detail:return 'caller_contract: ambiguous BTF type candidates'
 return 'caller_contract: BTF type candidate matching failure'

@lru_cache(maxsize=512)
def producer_logs(arm,ids):
 wanted={str(n)+'.verifier':n for n in ids};found={}
 for path in sorted((arm/'kvm').glob('*.tar.gz')):
  with tarfile.open(path)as archive:
   for member in archive:
    name=Path(member.name).name
    if name in wanted and member.isfile():
     found[wanted[name]]=(archive.extractfile(member).read().decode(errors='replace'),str(path.relative_to(ROOT))+'::'+member.name)
 return found

def record(row,batch,raw,full_load=False,producer=None):
 own=row.get('own_body_verdict','not_checked');is_own=own=='rejected'and not full_load
 message=(row.get('verifier_message')if is_own else row.get('load_verifier_message'))or row.get('verifier_message')or''
 category=(row.get('verifier_class')if is_own else row.get('load_verifier_class'))or classify(message)
 choice=decision(message,category)
 if producer and producer.get('producer_kind')=='caller_contract':choice=caller_choice(producer['producer_detail'])
 elif producer and producer.get('producer_kind')=='literal_null':
  choice=dict(group='not hint-able',lane='P/WK',fact='',reason='Actual native argument is literal NULL; a non-NULL hint would be false. Repair the checked nullable/NULL boundary composition, retaining valid source behavior')
 elif producer:
  choice=dict(group='not hint-able',lane='P',fact='',reason='Saved native call receives an actual frame pointer to a pointer-bearing record; requires checked local-record transport/ABI, not a field/type fact')
 label=caller_cause(producer['producer_detail'])if producer and producer.get('producer_kind')=='caller_contract'else normalized(message,category)
 return dict(id=row['id'],function=row['function'],batch=batch,**choice,cause=label,own_body_verdict=own,
  own_instruction=row.get('verifier_instruction'),load_instruction=row.get('load_verifier_instruction'),stop_subprogram=row.get('failed_subprogram')or'',
  rc=row.get('rc'),loader_stage=row.get('stage')or'',verifier_attempted=row.get('stock_verifier_attempted',False),
  saved_stop=message,source_record=str((raw/'batches'/f'{batch:04d}'/'per-function.jsonl.gz').relative_to(ROOT)),
  only_this_group_proven='unmeasured',later_stops_censored=True,
  **{k:(producer or{}).get(k,'')for k in PRODUCER_FIELDS})

def history(current):
 """Supplement only with saved paired changes; never merge their causal cohorts."""
 sequences=[];observed=defaultdict(set)
 base=ROOT/'experiments/proto/archive/typed-memory'
 for path in sorted(base.glob('*/changed-bodies.csv')):
  for row in csv_rows(path):
   name=row.get('function');before=row.get('before_cause','');after=row.get('after_cause','')
   if not name or not before:continue
   b=decision(before,classify(before));a=decision(after,classify(after))if after else None
   if before==after:continue
   if after and normalized(before,classify(before))==normalized(after,classify(after)):continue
   sequences.append(dict(function=name,before_group=b['group'],after_group=a['group']if a else'admitted'if row.get('after')=='admitted'else'unknown',before_stop=before,after_stop=after,after_verdict=row.get('after',''),current_unverified=name in current,source_table=str(path.relative_to(ROOT)),source_run=row.get('after_raw',''),scope='Separate historical paired recipe; not a same-program counterfactual'))
   if name in current:
    observed[name].add(b['group'])
    if a:observed[name].add(a['group'])
 return sequences,observed

def render(raw,out=OUT):
 raw=Path(raw).resolve()
 publication=read(raw/'stream-publication.json.gz');last=publication['batch'];allrows=[];functions=[];load_only=[];triaged=[]
 for i in range(last+1):
  arm=raw/'batches'/f'{i:04d}';audit=read(arm/'audit.json.gz');assert audit['own_body_evidence_matches']
  batch_rows=[json.loads(line)for line in gzip.open(arm/'per-function.jsonl.gz','rt')]
  candidates={r['id']:record(r,i,raw)for r in batch_rows if r['compiled']and r.get('own_body_verdict')!='admitted'}
  candidates={n:r for n,r in candidates.items()if (r['group']=='unknown'and ('[pointee STRUCT]'in r['cause']or r['saved_stop'].startswith('Caller passes invalid args')))or r['saved_stop'].startswith('Possibly NULL pointer passed to trusted arg')}
  logs=producer_logs(arm,tuple(sorted(candidates)))if candidates else{}
  for r in batch_rows:
   allrows.append(r);producer=None
   if r['id']in candidates:
    log,source=logs.get(r['id'],('',''));producer=stack_argument(candidates[r['id']]['saved_stop'],log)or caller_argument(candidates[r['id']]['saved_stop'],log)or null_argument(candidates[r['id']]['saved_stop'],log)
    if producer:producer['producer_source']=source
    after=record(r,i,raw,producer=producer)
    triaged.append(dict(function=r['function'],id=r['id'],batch=i,before_group=candidates[r['id']]['group'],after_group=after['group'],saved_stop=candidates[r['id']]['saved_stop'],**{k:(producer or{}).get(k,'')for k in PRODUCER_FIELDS if k!='producer_source'},source=source))
   if r['compiled']and r.get('own_body_verdict')!='admitted':functions.append(record(r,i,raw,producer=producer))
   elif r['compiled']and r.get('own_body_verdict')=='admitted'and r.get('rc')!=0:load_only.append(record(r,i,raw,True))
 counts=publication['counts'];assert len(allrows)==counts['completed']and len({r['function']for r in allrows})==len(allrows)
 assert sum(bool(r['compiled'])for r in allrows)==counts['compiled']
 assert len(functions)==counts['compiled']-counts['own_body_admitted']
 assert len(load_only)==counts['own_body_admitted']-counts['complete_load_admitted']
 current={r['function']:r for r in functions};sequences,historical=history(current)
 for r in functions:
  groups={r['group']}|historical[r['function']];r['all_observed_groups']=';'.join(sorted(groups));r['observed_only_primary_group']=groups=={r['group']}
 totals=Counter(r['group']for r in functions);H=totals['hint-able'];unknown=totals['unknown']
 summary=[]
 for g in GROUPS:
  selected=[r for r in functions if r['group']==g]
  summary.append(dict(group=g,primary_stop_functions=len(selected),observed_only_this_group=sum(r['observed_only_primary_group']for r in selected),observed_other_group_in_history=sum(not r['observed_only_primary_group']for r in selected),only_this_group_proven='unmeasured',lanes=';'.join(f'{k}:{v}'for k,v in sorted(Counter(r['lane']for r in selected).items())),later_stops_censored=len(selected)))
 ranked=[]
 for g in GROUPS:
  groups=defaultdict(list)
  for r in functions:
   if r['group']==g:groups[r['cause']].append(r)
  for rank,(c,rs)in enumerate(sorted(groups.items(),key=lambda p:(-len(p[1]),p[0])),1):ranked.append(dict(group=g,rank=rank,cause=c,functions=len(rs),lane='/'.join(sorted({r['lane']for r in rs})),own_rejected=sum(r['own_body_verdict']=='rejected'for r in rs),not_checked=sum(r['own_body_verdict']=='not_checked'for r in rs)))
 out.mkdir(parents=True,exist_ok=True);table_parts(out,'functions',functions)
 if load_only:table_parts(out,'own-admitted-load-refused',load_only)
 write(out/'groups.csv',summary);write(out/'causes.csv',ranked);write(out/'top10-causes.csv',[r for r in ranked if r['rank']<=10])
 if triaged:write(out/'producer-triage.csv',triaged)
 write(out/'lanes.csv',[dict(group=g,lane=lane,functions=n)for(g,lane),n in sorted(Counter((r['group'],r['lane'])for r in functions).items())])
 if sequences:table_parts(out,'historical-stop-chains',sequences)
 transitions=defaultdict(list)
 for r in sequences:transitions[(r['before_group'],r['after_group'])].append(r)
 write(out/'masking-summary.csv',[dict(before_group=a,after_group=b,paired_changes=len(rs),distinct_functions=len({r['function']for r in rs}),current_unverified_functions=len({r['function']for r in rs if r['current_unverified']}),scope='Historical paired recipes; selected population,not a predictive admission rate')for(a,b),rs in sorted(transitions.items())],['before_group','after_group','paired_changes','distinct_functions','current_unverified_functions','scope'])
 ceiling=[dict(metric=k,value=v)for k,v in dict(conditional_additional_hint_ceiling=H,existing_own_admitted=counts['own_body_admitted'],conditional_own_admitted_ceiling=counts['own_body_admitted']+H,optimistic_additional_including_unknown=H+unknown,guaranteed_additional_admissions=0,actual_new_hint_admissions_measured=0,hint_frontier_without_historical_other_group=sum(r['group']=='hint-able'and r['observed_only_primary_group']for r in functions)).items()]
 write(out/'ceiling.csv',ceiling)
 snapshot=dict(source_run=str(raw.relative_to(ROOT)),compiler=read(raw/'identity.json.gz')['git'],through_batch=last,**counts,unverified=len(functions),own_admitted_but_full_load_refused=len(load_only),hint_able=H,not_hint_able=totals['not hint-able'],unknown=unknown,hint_ceiling=H,new_compiler_calls=0,new_KVM_calls=0)
 write(out/'snapshot.csv',[snapshot])
 prior=csv_rows(out/'rounds.csv')if(out/'rounds.csv').exists()else[]
 prior=[r for r in prior if (r['source_run'],int(r['through_batch']))!=(snapshot['source_run'],last)]+[snapshot];write(out/'rounds.csv',prior)
 text=f'''# What hints can and cannot fix in the open-boundary census

Through published batch **{last}**: **{counts['completed']:,}/20,965 completed;{counts['compiled']:,} compiled;{counts['own_body_admitted']:,} own-body admitted;{len(functions):,} compiled without own-body admission**. Every such original is in the numbered [per-function CSVs](functions-01.csv),with exact saved stop,own/load PC,subprogram,stage,classification reason and owning lane. [Snapshot](snapshot.csv),[all updates](rounds.csv). Compiler`{snapshot['compiler']}`;image/configuration/limits are those of the unchanged active census. No compiler or KVM is run by this report.

| Group | Current first stops | Only this group observed* | Also another group in historical checks* | Owners |
|---|---:|---:|---:|---|
'''
 for r in summary:text+=f"| {r['group']} | {r['primary_stop_functions']:,} | {r['observed_only_this_group']:,} | {r['observed_other_group_in_history']:,} | {r['lanes']} |\n"
 text+='''\n*“Only observed” is a statement about saved evidence,not proof that this is the function's sole remaining blocker. All functions stop at a first failing obligation;unvisited instructions and unexamined bodies remain censored. Proven exclusive-blocker counts are **unmeasured for all three groups**,not zero. Historical checks use separate compiler/image/entry recipes;they identify observed masking and mixed obligations,not a causal change in the current program. The longitudinal supplement is limited to committed`experiments/proto/archive/typed-memory/*/changed-bodies.csv`tables;it is not an exhaustive search of all past experiments. Every current unverified census function is classified regardless of historical coverage. [Group counts](groups.csv),[lane totals](lanes.csv),[historical changed-stop chains](historical-stop-chains-01.csv),[counted transitions](masking-summary.csv). This selected historical population cannot supply an unbiased success-rate multiplier. [Semantic normalization readback](semantic-normalization-readback.csv) checks the same4676 batch221 originals:316 labels and0 owners change after removing incidental symbol/type-driven lock categories,with0 group or verdict changes. [Every correction](semantic-normalization.csv);the earlier source/tables remain compressed.\n'''
 text+=f"\n[Actual argument/caller triage](producer-triage.csv) inspects{len(triaged)} saved STRUCT-pointee, generic caller or possibly-NULL stops. {sum(str(r.get('producer_state','')).startswith('fp')for r in triaged)} receive a proved actual frame pointer at a native call and move unknown→not hint-able(P):local pointer-bearing record transport needs ABI/code shape work. {sum(r.get('producer_kind')=='literal_null'for r in triaged)} have an executed immediate-zero argument at the failing native call and move hint-able→not hint-able(P/WK):a non-NULL hint would be false;repair the checked boundary composition. Generic caller refusals additionally retain their immediately preceding executed-call explanation. Address-space/object representation and argument ABI failures stay separate from conditional range/permission facts;ambiguous type candidates remain unknown. No load-driver PC becomes an own-body PC. `expected=fp` means frame pointer(P/V),while `expected pointer to func` remains callback linkage(SC). This changes0 compilation,verdict,PC or link flags. Topological listings,prototype preambles and stale argument states supply no evidence. [Earlier same-batch readback](producer-triage-readback.csv) retains the initial99 corrections;the [caller/frame readback](../wk-entry-contract-triage-20261018/analysis.md) records the next complete saved-log analysis.\n"
 for g in GROUPS:
  text+=f'\n## {g}: top ten normalized stops\n\n| Cause | Functions | Owner | Own rejected /not checked |\n|---|---:|---|---|\n'
  for r in ranked:
   if r['group']==g and r['rank']<=10:text+=f"| {r['cause']} | {r['functions']} | {r['lane']} | {r['own_rejected']}/{r['not_checked']} |\n"
 text+=f'''\n## Ceiling and what remains unknown

**Hint ceiling: at most{H:,} additional own-body admissions among the classified hint-able frontier**,or at most{counts['own_body_admitted']+H:,}/{counts['compiled']:,} own admissions including those already admitted,conditional on every required fact being valid,proved and transported,and no later non-hint-able stop. This is an optimistic conditional ceiling,not an expected gain. It would be incorrect to say all{H:,} would verify. The data provides no positive guaranteed gain:the defensible range is0..{H:,}. If every unknown also turns out hint-able,the looser additional ceiling is{H+unknown:,}. [Ceiling scenarios](ceiling.csv).

This accounts for sequential masking by leaving downstream outcomes unknown rather than summing past hint gains or declaring exclusive blockers. The saved paired experiments show real NULL→callback ABI,range/code shape→write-authority,andNULL→untrusted/expired transitions,including advances with zero admissions. The “only observed” column is useful for prioritization but is not substituted for the upper bound;old non-hint-able stops may already be fixed in today's different recipe. The remaining experiment is matched staged discharge of actual proved facts and re-verification of each newly exposed stop,without weakening checks or changing budgets.

Hint-able means the *check asks for a fact*:valid non-NULL phase,bounds/extent/alignment,live trusted typed value,or legitimate write ownership. It does not mean the fact is true or that an unchecked annotation is allowed. All initialization,writers,aliases,publication,bulk effects and lifetime must justify it;intentional NULL,expired values and genuinely read-only storage still refuse. Symbolic/negative BTF offsets,partial pointer-member operations,opaque/prototype/callback ABIs and missing native bindings require representation,dispatch,contract or code-shape work and are not counted as mere bounds/type hints. A STRUCT scalar-pointee error remains unknown until its actual producer distinguishes typed incoming objects from stack/transport obligations. Untrusted-or-expired and incompatible-pointee stops likewise retain triage.

There are also **{len(load_only)} own-admitted originals whose complete load refuses elsewhere**,retained separately in [own-admitted/load-refused CSVs](own-admitted-load-refused-01.csv). They are not relabeled as failed own bodies or dropped from the full-load accounting. The headline denominator is compiled minus own-body admitted;complete-load and all-eBPF closure remain separate. Neither this ceiling nor native-set satisfaction establishes a replaceable closure or a new linked function.

Raw source:`{raw.relative_to(ROOT)}/batches/NNNN/per-function.jsonl.gz`,with the published named-body audits and saved KVM triplets. Compressed projections are under`{raw.relative_to(ROOT)}/hint-triage/`;canonical IR/BTF/images are neither copied nor modified. Numbered data CSVs remain≤1MB. The watcher includes each newly published batch and publishes explicit paths;this is receipt analysis,not another coverage epoch. The [initial independent data readback](initial-readback.csv) checks all4,635 originals through batch220 against their exact saved stop and own PC;four host test methods protect opaque ABI versus hint facts,normalization,unchecked-body PCs,relative paths and the separate full-load-only cohort. Raw host controls/readback remain under`hint-triage/`. The first CLI reader stopped before publication on relative-versus-absolute path spelling;`hint-triage-initial-path-error.txt.gz` retains that host refusal. Normalizing the reader input changes0 verdicts.
'''
 (out/'analysis.md').write_text(historical_links(text,out))
 evidence=raw/'hint-triage';evidence.mkdir(exist_ok=True)
 with gzip.open(evidence/(f'snapshot-{last:04d}.jsonl.gz'),'wt')as f:
  for r in functions:f.write(json.dumps(r,sort_keys=True)+'\n')
 (evidence/'latest.json.gz').write_bytes(gzip.compress(json.dumps(snapshot,sort_keys=True).encode(),mtime=0))
 (evidence/'reader.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
 return snapshot

def status_line(text,line):
 if re.search(r'^unverified:.*$',text,re.M):return re.sub(r'^unverified:.*$',lambda _:line,text,flags=re.M)
 marker=next((x for x in text.splitlines()if x.startswith(('All-eBPF closure-complete:','Open-boundary whole image:'))),None)
 if marker is not None:return text.replace(marker,marker+'\n\n'+line,1)
 return text.rstrip()+'\n\n'+line+'\n'

def refresh(raw,commit=False):
 with locked(ROOT)as phase:
  out=report_out(raw);snapshot=render(raw,out);status=ROOT/'experiments/wk-whole-kernel/STATUS.md';text=status.read_text()
  link=os.path.relpath(out/'analysis.md',ROOT/'experiments/wk-whole-kernel')
  line=f"unverified: hint-able {snapshot['hint_able']:,} / not hint-able {snapshot['not_hint_able']:,} / unknown {snapshot['unknown']:,}; hint ceiling {snapshot['hint_ceiling']:,} additional (conditional upper bound; later stops censored; {snapshot['completed']:,}/20,965 measured). [Classification]({link})."
  status.write_text(status_line(text,line))
  selected=[str(p.relative_to(ROOT))for p in out_files(out)]+['experiments/wk-whole-kernel/STATUS.md']
  if commit:submit_locked(ROOT,phase,selected)
  return snapshot

def out_files(out=OUT):return sorted(p for p in out.iterdir()if p.is_file())

def initial_raw(raw,follow_current,root=ROOT):
 """A following reader need not pin an obsolete corpus in its argv."""
 if raw is not None:return Path(raw)
 if not follow_current:raise ValueError('--raw is required without --follow-current')
 published=sorted((Path(root)/'results').glob('wk-open-image-*/stream-publication.json.gz'))
 if not published:raise ValueError('no published whole-image epoch is available')
 return published[-1].parent

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path);p.add_argument('--watch',action='store_true');p.add_argument('--commit',action='store_true');p.add_argument('--follow-current',action='store_true');a=p.parse_args();last=None
 try:a.raw=initial_raw(a.raw,a.follow_current)
 except ValueError as error:p.error(str(error))
 while True:
  try:
   if a.follow_current:
    from open_image_watch import published_run
    a.raw=published_run(a.raw)
   number=read(a.raw/'stream-publication.json.gz')['batch']
   cursor=(str(a.raw.resolve()),number)
   if cursor!=last:
    result=refresh(a.raw,a.commit);print(json.dumps(result),flush=True);last=cursor
  except Exception:
   if not a.watch:raise
   (a.raw/'hint-triage-watch-error.txt.gz').write_bytes(gzip.compress(traceback.format_exc().encode(),mtime=0));traceback.print_exc()
  if not a.watch:return
  time.sleep(30)
if __name__=='__main__':main()
