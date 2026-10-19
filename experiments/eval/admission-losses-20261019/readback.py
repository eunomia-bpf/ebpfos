"""Read real saved entry failures and ELF BTF without compiling or loading code."""
from pathlib import Path
import csv,ctypes,gzip,hashlib,io,json,subprocess,sys,tarfile,tempfile

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'experiments/wk-whole-kernel')]
from cache import Cache
from runtime.measurement import table
from publication import submit

class BTF:
 def __init__(self,path):
  self.lib=ctypes.CDLL('libbpf.so.1')
  for name,args,result in [('btf__parse',[ctypes.c_char_p,ctypes.c_void_p],ctypes.c_void_p),('libbpf_get_error',[ctypes.c_void_p],ctypes.c_long),('btf__type_cnt',[ctypes.c_void_p],ctypes.c_uint),('btf__type_by_id',[ctypes.c_void_p,ctypes.c_uint],ctypes.c_void_p),('btf__name_by_offset',[ctypes.c_void_p,ctypes.c_uint],ctypes.c_char_p),('btf__free',[ctypes.c_void_p],None)]:
   f=getattr(self.lib,name);f.argtypes=args;f.restype=result
  self.btf=self.lib.btf__parse(str(path).encode(),None)
  if self.lib.libbpf_get_error(self.btf):raise ValueError('libbpf BTF parse failed: '+str(path))
 def close(self):self.lib.btf__free(self.btf)
 def record(self,index):
  if not index:return dict(id=0,kind=0,name='void',value=0,vlen=0,address=0)
  address=self.lib.btf__type_by_id(self.btf,index)
  if not address:raise ValueError('missing BTF type '+str(index))
  name,info,value=(ctypes.c_uint32*3).from_address(address)
  return dict(id=index,kind=(info>>24)&31,name=(self.lib.btf__name_by_offset(self.btf,name)or b'').decode(),value=value,vlen=info&65535,address=address)
 def view(self,index):
  result=[];seen=set()
  while index and index not in seen:
   seen.add(index);r=self.record(index);result.append({k:v for k,v in r.items()if k!='address'})
   if r['kind']not in [2,8,9,10,11,18]:break
   index=r['value']
  return result
 def prototypes(self,function):
  encoded='__wk_btf_'+function.encode().hex();found=[]
  for index in range(1,self.lib.btf__type_cnt(self.btf)):
   r=self.record(index)
   if r['kind']!=12 or r['name']not in [function,encoded]:continue
   prototype=self.record(r['value']);assert prototype['kind']==13
   for arg in range(prototype['vlen']):
    name,type_id=(ctypes.c_uint32*2).from_address(prototype['address']+12+arg*8)
    found.append(dict(argument=arg,argument_name=(self.lib.btf__name_by_offset(self.btf,name)or b'').decode(),types=self.view(type_id)))
  if not found:raise ValueError('root prototype absent: '+function)
  return found
 def named(self,name):
  return[{k:v for k,v in self.record(i).items()if k!='address'}for i in range(1,self.lib.btf__type_cnt(self.btf))if self.record(i)['name']==name]
 def members(self,index):
  r=self.record(index);result=[]
  if r['kind']not in [4,5]:return result
  for i in range(r['vlen']):
   name,type_id,offset=(ctypes.c_uint32*3).from_address(r['address']+12+i*12)
   result.append(dict(name=(self.lib.btf__name_by_offset(self.btf,name)or b'').decode(),offset=offset,types=self.view(type_id)))
  return result

def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/open-image-current.json').read_text());current=ROOT/state['raw'];before=ROOT/'results/wk-open-image-20261019T033119Z';raw=current/'idmap-entry-loss-readback';raw.mkdir(exist_ok=True)
 names=['capable_wrt_inode_uidgid','privileged_wrt_inode_uidgid'];facts=[];prototypes=[];records=[];logs=[];cache=Cache(ROOT/'results/wk-cache',raw)
 linked={r['function']:r for r in csv.DictReader((ROOT/'experiments/wk-whole-kernel/linked-coverage/functions.csv').open())if r['function']in names}
 try:
  for phase,source in [('before',before),('after',current)]:
   rows={r['function']:r for r in map(json.loads,gzip.decompress((source/'per-function.jsonl.gz').read_bytes()).splitlines())if r['function']in names}
   batch=source/'batches/0061';context=json.loads(gzip.decompress((batch/'verdict-cache-inputs.json.gz').read_bytes()))
   for name in names:
    r=rows[name];index=r['id'];identity=context['objects'][str(index)];obj=cache.read_blob(identity)
    assert hashlib.sha256(obj).hexdigest()==identity
    with tempfile.TemporaryDirectory(prefix='idmap-btf-',dir=state['build'])as scratch:
     path=Path(scratch)/'actual-load.o';path.write_bytes(obj);btf=BTF(path)
     try:
      args=btf.prototypes(name);types=btf.named('mnt_idmap')
      for t in types:t['members']=json.dumps(btf.members(t['id']),sort_keys=True)
     finally:btf.close()
    for arg in args:prototypes.append(dict(phase=phase,function=name,argument=arg['argument'],argument_name=arg['argument_name'],type_chain=json.dumps(arg['types'],sort_keys=True)))
    for t in types:records.append(dict(phase=phase,function=name,**t))
    log=None;archive_name=None
    for archive in sorted((batch/'kvm').glob('*.tar.gz')):
     with tarfile.open(archive,'r:gz')as t:
      for member in [f'./{index}.verifier',f'{index}.verifier']:
       try:log=t.extractfile(member).read().decode();archive_name=str(archive.relative_to(ROOT));break
       except KeyError:continue
     if log is not None:break
    if log is None:raise ValueError('actual saved verifier log unavailable: '+name)
    lines=log.splitlines();diagnostic=[line for line in lines if any(word in line for word in ['reference type','Caller passes invalid','Validating','safe for any args','processed '])]
    entry=''
    if phase=='after':
     at=next(i for i,line in enumerate(lines)if line.startswith('25: (85) call'))
     entry='\n'.join(lines[max(0,at-4):at+1])
    logs.append(dict(phase=phase,function=name,archive=archive_name,verifier_SHA256=hashlib.sha256(log.encode()).hexdigest(),diagnostic=diagnostic))
    facts.append(dict(phase=phase,function=name,id=index,input_IR_SHA256=r['input_ir_hash'],load_object_SHA256=identity,compiled=int(r['compiled']),own_body_verdict=r['own_body_verdict'],complete_load_admitted=int(r.get('rc')==0 and r.get('admitted',False)),load_PC=r.get('load_verifier_instruction'),global_functions=r['global_functions'],verifier_class=r.get('load_verifier_class'),diagnostic=' | '.join(diagnostic[-6:]),wrapper_call_state=entry,still_in_historical_named_union=int(name in linked),earlier_link_sources=linked.get(name,{}).get('evidence_sources',''),owner='V/P',new_compiler_calls=0,new_KVM_calls=0))
  for name in names:assert len({r['input_IR_SHA256']for r in facts if r['function']==name})==1
  image=BTF(Path(json.loads(gzip.decompress((current/'identity.json.gz').read_bytes()))['kernel_build'])/'vmlinux')
  try:
   native=image.named('mnt_idmap')
   for t in native:t['members']=json.dumps(image.members(t['id']),sort_keys=True)
  finally:image.close()
  for t in native:records.append(dict(phase='image',function='',**t))
  table(HERE,'functions',facts);table(HERE,'prototypes',prototypes);table(HERE,'mnt-idmap-types',records)
  table(HERE,'counts',[dict(original_functions=2,unchanged_source_IR_hashes=2,before_compiled=2,after_compiled=2,before_own_admitted=2,after_own_admitted=0,before_complete_loads=2,after_complete_loads=0,after_body_checks_reached=0,changed_emitted_root_interfaces=2,live_links_removed_by_this_readback=0,new_compiler_calls=0,new_KVM_calls=0)])
  table(HERE,'host-refusals',[dict(stage='image BTF metadata path',initial_path='kernel-build/vmlinux.btf',outcome='host parse failed;path absent',actual_pipeline_path='kernel-build/vmlinux',new_compiler_calls=0,new_KVM_calls=0,scope='failed source andexception summary retained;full stderr not retained')])
  (HERE/'analysis.md').write_text('''# Two inode admission losses stop before the root body

Raw:`results/wk-open-image-20261019T194106Z/idmap-entry-loss-readback/`,with the original before/after triplets in both full epochs’`batches/0061/kvm/`. This is a readback of four saved KVM verdicts andactual loaded objects through the standard libbpf BTF parser,not another compiler orKVM run. Objects are read by their saved content keys under the P9 cache lease;temporary derived ELF files aredeleted immediately. Canonical inputs areborrowed in place.

Both `capable_wrt_inode_uidgid` and`privileged_wrt_inode_uidgid` keep identical per-function input IR hashes andstill compile. Their prior own/global-body andcomplete-load admissions become**not_checked/failed load**,at wrapper PC25,before either root’s independent body check. These aretwo admission losses,not two newly rejected bodies orremoved live links. Both remain in the checked historical named union throughRT-batch-38,withno actual-call witness there;these changed objects do not replace those earlier source/image receipts. [Every identity,verdict andstop](functions.csv),[counts](counts.csv). Triage owner:V/P;no causal compiler commit isisolated by these differing full recipes.

The emitted [root interfaces](prototypes.csv) change. Before,capable exposes inode/cap/extra-memory arguments;after,it exposes idmap/inode/cap. Before,privileged exposes unused-address/inode/extra-memory;after,it exposes unused-address/idmap/inode. The old wrappers admit;the new wrappers fail the root’s nominal reference check. Capable receives R1=`ptr_mnt_idmap()` froma kernel global;privileged receives R2=`map_value(ks=4,vs=136)` fromfixture memory. Both receive non-null inode pointers fromthe actual file/VMA producer. The CSV retains the precise wrapper-call states:bounded fixture bytes do not establish a kernel nominal pointer. A source-root name andunchanged original IR hash do not make these emitted-call contracts interchangeable.

The current capable stop is`arg#0 reference type(STRUCT mnt_idmap) has no matches`;privileged stops at`arg#1 reference type(FWD mnt_idmap) has no matches`. Both logs then say`Caller passes invalid args into func#2`. [Actual record/member descriptions](mnt-idmap-types.csv) retain all same-named records,including complete136-byte/three-member image types andthe forward declaration. A complete same-size source record also fails,so the pair cannot be reduced to a forward-declaration-only cause. These observations do not prove the old specialization source-equivalent,establish which nested nominal comparison fails,orjustify erasing either interface requirement. No argument substitution,placeholder body,new native declaration orverifier waiver isintroduced.

The initial host metadata reader incorrectly assumed`kernel-build/vmlinux.btf`. The measured pipeline’s existing image_btf() uses`kernel-build/vmlinux`;the missing-file parse fails before any guest. Its failed source andexception summary remain compressed beside the final reader;full initial stderr wasnot retained. [Host refusal](host-refusals.csv) records this explicitly. The repaired readback parses the actual image directly anddoesnot copy it. All original image identities,4CPU/4GiB,1M instruction budget andinherited2048-subprogram limit versusupstream256 stay unchanged. Full source closure,entry eligibility andnew live execution remain unestablished by this readback.
''')
  (raw/'readback.json.gz').write_bytes(gzip.compress(json.dumps(dict(functions=facts,prototypes=prototypes,types=records,verifier_excerpts=logs),sort_keys=True).encode(),mtime=0));(raw/'reader.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
  print(json.dumps(dict(functions=facts,prototypes=prototypes,types=records)),flush=True)
 finally:cache.close(complete=True)
 submit(ROOT,[*HERE.glob('*.csv'),HERE/'analysis.md',Path(__file__)],note='WK two current inode admission losses:source IR hashes unchanged,both compile,butroot interfaces change andbothstop atwrapperPC25 beforebody checking. Actual P9 load objects/standard libbpf BTF andsavedKVM logs read;0newcompiler/KVM/links. STRUCT andFWD idmap stops kept separate;no inferred causal commit orweakened requirement. Initial missing image-name host read retained.')

def recovery():
 pin=subprocess.check_output(['git','rev-parse','e562534e7'],cwd=ROOT,text=True).strip();base='experiments/v-verifier/INFERRED-NUMERIC-REGRESSIONS-20261019/'
 def source(name):return list(csv.DictReader(io.StringIO(subprocess.check_output(['git','show',pin+':'+base+name],cwd=ROOT,text=True))))
 frozen={r['function']:r for r in csv.DictReader((HERE/'functions.csv').open())if r['phase']=='after'}
 incoming=source('functions.csv');joined=[]
 for r in incoming:
  assert r['object_before_sha256']==frozen[r['function']]['load_object_SHA256']
  assert r['ordered_candidate_rc']=='0'and r['newly_admitted_scoped']=='1'and r['admissions_lost']=='0'
  joined.append(dict(**r,source_commit=pin,before_object_matches_frozen_WK=1,new_WK_compiler_calls=0,new_WK_KVM_calls=0,source_raw_now_available=0))
 assert len(joined)==2
 ordered=source('ordered-replay.csv');assert len(ordered)==4
 table(HERE,'published-recovery',joined);table(HERE,'published-ordered-replay',ordered)
 state=json.loads((ROOT/'.build/wk-whole-kernel/open-image-current.json').read_text());raw=ROOT/state['raw']/'idmap-entry-loss-readback'
 (raw/'published-recovery-intake.json.gz').write_bytes(gzip.compress(json.dumps(dict(pin=pin,functions=joined,ordered=ordered,scope='committed V extracts;exact before-object hash join;V raw already retired;no fresh WK execution')).encode(),mtime=0))
 paragraph='''<!-- PUBLISHED SCOPED RECOVERY -->
V subsequently publishes[scoped recovery2/2](../../v-verifier/INFERRED-NUMERIC-REGRESSIONS-20261019/analysis.md) in e562534e7. [Both exact joins](published-recovery.csv) match its old loaded-object hashes toour frozen after objects;the candidate objects andverdicts remain a separate compiler context. Both current idmap formals haveclosed numeric use graphs;the shared compiler rechecks that proof andselects its existing address-word ABI despite inferred object-role attributes. Stronger declaration contracts,loads,stores,escapes andunknown consumers retain their interfaces. This isnot a guessed pointee orverifier waiver.

[V’s ordered replay](published-ordered-replay.csv) supplies the missing load-context evidence:the unchanged complete-record object admits cold,butloading the FWD object first makes both old objects reject;both candidates then admit inthat guest. V identifies a name-only native candidate-cache lookup. This scopes the complete-record failure tocache history;our first metadata readback alone didnot isolate that effect. The shared fix changes compiler representation only;kernel cache/verifier semantics andbudgets remain unchanged. It doesnot license claiming that all nominal mismatches arecache effects.

The public named pipeline links both candidates2→0→2→0 withten entry-byte checks. It witnesses768 compiled capable calls andtwo active filesystem windows×128 observations matching separate native. Privileged links buthaszero sampled calls. Both names werealready inRT-batch-38:whole-image added names0;the named collector nowadds the capable witness. These areV’s scoped KVM executions,intaken here with0additional WK compiler/KVM calls. Source raw wasretired afterV’s pushed artifacts;this intake uses committed extracts andstarts no fresh raw replay. The fixed6d05236c full epoch keeps its two original losses until a later compiler epoch measures new objects. Neither its published totals nora whole-image containing-run recovery isbackfilled fromthis two-name scope.
<!-- END PUBLISHED SCOPED RECOVERY -->'''
 p=HERE/'analysis.md';text=p.read_text();a='<!-- PUBLISHED SCOPED RECOVERY -->';b='<!-- END PUBLISHED SCOPED RECOVERY -->'
 if a in text:i=text.index(a);j=text.index(b)+len(b);text=text[:i]+paragraph+text[j:]
 else:text=text.rstrip()+'\n\n'+paragraph+'\n'
 text=text.replace('# Two inode admission losses stop before the root body','# Inode admission losses and exact-object scoped recovery');p.write_text(text)
 (raw/'reader.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0));submit(ROOT,[p,HERE/'published-recovery.csv',HERE/'published-ordered-replay.csv',Path(__file__)],note='WK exact-object V e562534e7 intake:both before hashes match the2frozen WK losses;scoped2/2recover/0lost,768capable calls,privilegedunwitnessed;0newnames and0additional WK compiler/KVM. Cold/ordered outcomes stay separate;fixed full epoch totals unchanged;V raw already retired afterpush.')
 print(json.dumps(dict(published_scoped_recoveries=len(joined),new_WK_compiler_calls=0,new_WK_KVM_calls=0)),flush=True)

if __name__=='__main__':
 if '--recovery-only'not in sys.argv:main()
 recovery()
