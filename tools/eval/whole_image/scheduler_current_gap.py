"""Join the complete current scheduler verdict cut to checked historical link names."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,gzip,io,json,sys
ROOT=Path(__file__).resolve().parents[3];sys.path[:0]=[str(ROOT),str(Path(__file__).parent)]
from runtime.measure.measurement import table,table_rows
from publication import locked,submit_locked

def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/open-image-current.json').read_text());raw=ROOT/state['raw'];source=ROOT/'experiments/wk-whole-kernel/open-image'/raw.name;out=source/'scheduler-current-gap';out.mkdir(exist_ok=True)
 with locked(ROOT)as phase:
  read=lambda p:list(csv.DictReader(io.StringIO(p.read_text())))
  frozen=[r for r in table_rows(source/'delta','functions')if r['scheduler']=='1'];assert len(frozen)==len({r['function']for r in frozen})==827
  names={r['function']for r in read(ROOT/'experiments/wk-whole-kernel/linked-coverage/functions.csv')}
  intake={r['function']:r for r in read(ROOT/'experiments/wk-whole-kernel/linked-coverage/link-gap-functions.csv')if r['currently_linked']=='0'}
  batches={r['function']:r for p in sorted(source.glob('batch-*.csv'))for r in read(p)}
  joined=[];classes=defaultdict(list);details=Counter()
  for r in frozen:
   name=r['function'];b=batches[name];compiled=r['after_compiled']=='1';linked=name in names;own=r['after_own']=='1';complete=r['after_complete']=='1';category='';owner='';detail='';scope='current per-function verifier/artifact receipt'
   if compiled and not linked:
    if complete:
     prior=intake.get(name)
     if prior:category='historical link refusal: '+prior['classification'];detail=prior['reason_class'];owner='RT/P';scope='current load admitted; earlier separate-artifact RT refusal, not a new link attempt'
     else:category='complete load admitted; no checked link receipt';owner='RT/P';scope='current load admission joined to historical named union; no link attempted here'
    else:category=r['after_complete_cause']if own else r['after_own_cause'];owner=b['owner'];detail=category
    category=category or'unknown saved stop';classes[category].append(name);details[(category,detail,owner)]+=1
   joined.append(dict(function=name,compiled=int(compiled),own_body_admitted=int(own),complete_load_admitted=int(complete),linked_in_named_union=int(linked),compiled_but_unlinked=int(compiled and not linked),cause=category,owner=owner,detail=detail,source_scope=scope))
  gaps=[r for r in joined if r['compiled_but_unlinked']];counts=dict(functions=827,compiled=sum(r['compiled']for r in joined),own_body_admitted=sum(r['own_body_admitted']for r in joined),complete_load_admitted=sum(r['complete_load_admitted']for r in joined),linked_in_named_union=sum(r['linked_in_named_union']for r in joined),compiled_linked=sum(r['compiled']and r['linked_in_named_union']for r in joined),compiled_but_unlinked=len(gaps),current_complete_unlinked=sum(r['complete_load_admitted']for r in gaps),current_own_rejected_unlinked=sum(not r['own_body_admitted']for r in gaps),new_compiler_calls=0,new_KVM_calls=0,new_linked_names=0)
  assert counts['compiled']==counts['compiled_linked']+counts['compiled_but_unlinked']
  zeros={'assembly: inline asm':'P','codegen: unimplemented opcode':'U','dependency not compiled':'P/U/V/SC'}
  ranked=[dict(cause=c,functions=len(classes[c]),owner='/'.join(sorted({r['owner']for r in gaps if r['cause']==c}))if classes[c]else zeros[c])for c in set(classes)|set(zeros)];ranked.sort(key=lambda r:(-r['functions'],r['cause']))
  table(out,'functions',joined);table(out,'counts',[counts]);table(out,'classes',ranked);table(out,'reason-breakdown',[dict(cause=c,detail=d,owner=o,functions=n)for(c,d,o),n in sorted(details.items(),key=lambda r:(-r[1],r[0]))])
  receipt=raw/'scheduler-current-gap.json.gz';receipt.write_bytes(gzip.compress(json.dumps(dict(state=state,counts=counts,rows=joined,classes=ranked),sort_keys=True).encode(),mtime=0))
  text='# Current scheduler compiled-to-link gap\n\nRaw: `'+str(receipt.relative_to(ROOT))+'`. All827 scheduler functions have current saved verdicts on compiler'+state['revision']+',aa8331 L1 image,4CPU/4GiB,unchanged1M/inherited2048-subprogram cap. This is a receipt join,not another compiler/KVM run orlink attempt.\n\n'+str(counts['compiled'])+' compile,'+str(counts['own_body_admitted'])+' own bodies and'+str(counts['complete_load_admitted'])+' complete loads admit. Of'+str(counts['linked_in_named_union'])+' scheduler names in the historical checked union,'+str(counts['compiled_linked'])+' compile in this current artifact context. **'+str(len(gaps))+' compiled names lack a checked link in the union**,including'+str(counts['current_complete_unlinked'])+' current complete admissions. Linked names that do not compile here remain backed by other source/image cohorts;this join neither invalidates them norclaims them verified onthis image. [All names](functions.csv),[counts](counts.csv).\n\n| Normalized cause alone | Functions | Owner |\n|---|---:|---|\n'
  visible=ranked[:8]+[r for r in ranked if r['cause']in zeros and r not in ranked[:8]]
  text+='\n'.join('| '+r['cause']+' | '+str(r['functions'])+' | '+r['owner']+' |'for r in visible)+'\n\n[Every cause](classes.csv) isranked without idiom cross-products. [Details](reason-breakdown.csv) keep individual entry-contract reasons below their class. Historical RT entry/missing-native/runtime refusals are visibly labeled:they describe separate prior artifacts,not a fresh refusal ofthe current admitted object. Missing-native bodies stay separate andreceive no independent link credit through inlining. This doesnot replace real entry execution,source equivalence orper-call cost.\n'
  (out/'analysis.md').write_text(text)
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';body=status.read_text();old='[Compiled/unlinked scheduler join](';i=body.find(old)
  if i<0:i=body.find('[Current compiled/unlinked scheduler join](')
  if i<0:i=body.find('[Current scheduler gap](')
  if i>=0:
   end=body.find(' Different artifacts remain distinct diagnoses.',i)
   if end<0:end=body.find(' Prior link refusals/artifacts stay distinct.',i)
   if end>=0:
    leading=[r for r in ranked if r['functions']][:3];line='[Current scheduler gap](open-image/'+raw.name+'/scheduler-current-gap/analysis.md):'+str(len(gaps))+' names;'+','.join(r['cause']+' '+str(r['functions'])+'('+r['owner']+')'for r in leading)+'.'
    body=body[:i]+line+body[end:]
  status.write_text(body);submit_locked(ROOT,phase,[*out.iterdir(),status,Path(__file__)],note='WK current827 scheduler receipt join: '+str(counts['compiled'])+' compiled/'+str(counts['own_body_admitted'])+' own/'+str(counts['complete_load_admitted'])+' complete;'+str(len(gaps))+' compiled without checked union link. Causes ranked alone/owners;historical link refusals labeled separately;0compiler/KVM/link calls.')
 print(json.dumps(dict(counts=counts,leading=ranked[:5])),flush=True)

if __name__=='__main__':main()
