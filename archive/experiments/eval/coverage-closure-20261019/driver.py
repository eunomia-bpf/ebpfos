"""Audit the current published prefix using actual loaded objects and cached proofs."""
from pathlib import Path
import argparse,csv,gzip,json,sys,traceback
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'tools/eval/whole_image')]
from object_closure import measure,prior_proofs,published_rows
from publication import locked,submit_locked
from runtime.measure.measurement import table

def matched_prefix(source,out,previous):
 """Compare established artifact proofs on the immutable audited population."""
 snapshot=json.loads(gzip.decompress((source/'object-closure'/out.name/'input-snapshot.json.gz').read_bytes()))
 names=set()
 for index in range(snapshot['publication']['batch']+1):
  with gzip.open(source/'batches'/f'{index:04d}'/'per-function.jsonl.gz','rt')as stream:
   names.update(json.loads(line)['function']for line in stream)
 assert len(names)==snapshot['counts']['published_originals']
 proofs=prior_proofs([previous]);old_rows,_=published_rows(previous)
 old={r['function']for r in old_rows if r['function']in names and(r['function'],r.get('verdict_cache_key'))in proofs}
 with(out/'functions.csv').open()as stream:rows=list(csv.DictReader(stream))
 new={r['function']for r in rows if r['emitted_closure_complete']=='1'}
 assert new<=names and len(new)==snapshot['counts']['current_emitted_closures']
 table(out,'matched-prefix-delta',[dict(previous_run=previous.name,current_run=source.name,matched_original_names=len(names),previous_established_emitted_closures=len(old),current_established_emitted_closures=len(new),gained=len(new-old),lost=len(old-new),new_original_compiles=0,new_KVM_calls=0,new_links=0,scope='same audited original-name prefix; each epoch retains its own exact object/recipe/verdict proof; full-source and linked-artifact equivalence unproved')])
 table(out,'matched-prefix-changes',[dict(function=name,change=change)for change,changed in [('gained',new-old),('lost',old-new)]for name in sorted(changed)],['function','change'])
 paragraph='On the same '+str(len(names))+' original-name prefix, [matched prior/current proofs](matched-prefix-delta.csv) are **'+str(len(old))+'→'+str(len(new))+'; +'+str(len(new-old))+'/−'+str(len(old-new))+'**. [Named changes](matched-prefix-changes.csv) retain both directions. The prior full population of1599 is not this prefix and cannot define a loss. Each epoch retains its own exact emitted-object/recipe/verdict proof; equal counts do not prove source equivalence.\n'
 with locked(ROOT)as phase:
  p=out/'analysis.md';text=p.read_text();a='<!-- MATCHED PREFIX -->';b='<!-- END MATCHED PREFIX -->';block=a+'\n'+paragraph+b
  if a in text:before,rest=text.split(a,1);_,after=rest.split(b,1);text=before+block+after
  else:text=text.rstrip()+'\n\n'+block+'\n'
  p.write_text(text)
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';lines=status.read_text().splitlines()
  for i,line in enumerate(lines):
   if line.startswith('Current emitted closure:'):lines[i]='Current emitted closure: [prefix artifact audit](open-image/'+source.name+'/'+out.name+'/analysis.md):'+str(len(new))+' closures/'+str(len(names))+' measured names;'+str(snapshot['counts']['reused_same_receipt_closures'])+' exact reuse,0newKVM/links. Matched prefix '+str(len(old))+'→'+str(len(new))+' (+'+str(len(new-old))+'/−'+str(len(old-new))+'). Source andlinked-artifact closure unproved;prior full1599 isdifferent population.'
  status.write_text('\n'.join(lines)+'\n');submit_locked(ROOT,phase,[p,out/'matched-prefix-delta.csv',out/'matched-prefix-changes.csv',status,Path(__file__)],note='WK emitted-closure matched-prefix comparison:'+str(len(old))+'→'+str(len(new))+' (+'+str(len(new-old))+'/−'+str(len(old-new))+') across'+str(len(names))+' original names;retained exact capsules only,0newcompilation/KVM/links;full-source/linked-artifact equivalence unproved.')
 return dict(matched_names=len(names),previous=len(old),current=len(new),gained=len(new-old),lost=len(old-new))

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--matched-only',action='store_true');parser.add_argument('--out-name',default='closure-prefix');args=parser.parse_args()
 s=json.loads((ROOT/'.build/wk-whole-kernel/open-image-current.json').read_text());source=ROOT/s['raw'];out=ROOT/'archive/experiments/wk-whole-kernel/open-image'/source.name/args.out_name;out.mkdir(exist_ok=True)
 previous=ROOT/'results/wk-open-image-20261019T033119Z'
 if args.matched_only:
  print(json.dumps(matched_prefix(source,out,previous)),flush=True);return
 raw=source/'object-closure'/out.name
 with locked(ROOT)as phase:
  analysis=out/'analysis.md';analysis.write_text('# Current prefix emitted-closure audit\n\nRaw:`'+str(raw.relative_to(ROOT))+'/`. Audit pending. The sole whole-image batch andapplication guest continue. This checks actual admitted load objects andsaved per-subprogram KVM evidence,withreal compiled helpers andchecked native boundaries. Identical old object/recipe/verdict proofs reuse;only changed artifact graphs get host LLVM readback. There isno new original-source compilation,KVM verification orlive linking. This is emitted artifact closure,not full-source orlinked-artifact equivalence.\n')
  table(out,'counts',[dict(phase='pending host artifact audit',new_original_compiles=0,new_KVM_calls=0,new_links=0)])
  submit_locked(ROOT,phase,[analysis,out/'counts.csv',Path(__file__)],note='WK current published-prefix emitted-closure audit launched withsame P9 objects/verdicts andprior exact proofs;0neworiginal compiles/KVM/links. Only changed emitted graphs get host LLVM readback;source/linked-artifact closure remain separate.')
 try:
  result=measure(source,out,jobs=4,reuse_from=[ROOT/'results/wk-open-image-20261019T033119Z']);c=result
  text='# Current prefix emitted-closure audit\n\nRaw:`'+str(raw.relative_to(ROOT))+'/`. Snapshot covers'+str(c['published_originals'])+' published originals and'+str(c['current_complete_loads_examined'])+' admitted actual load objects. **'+str(c['current_emitted_closures'])+' emitted artifact closures**,including'+str(c['reused_same_receipt_closures'])+' identical object/recipe/verdict proof reuses and'+str(c['freshly_audited_emitted_closures'])+' newly audited graphs. [Counts](counts.csv),[every function](functions.csv),[independent LLVM readback](independent-readback.csv),[first audit stops](audit-stops.csv),[first missing emitted bodies](missing-body-first-stops.csv).\n\nEach proof uses real compiled global helper bodies andactual per-subprogram KVM admission evidence. Declared checked native calls remain native;they do not establish compiled source closure. This host audit starts0new original-source compiles,0KVM guests and0links;fresh LLVM artifact readback isnot another verifier run. Full source equivalence,source-callee independence andclosure ofthe historically linked artifacts remain unproved. The running census may publish more originals afterthis immutable audit snapshot;no unmeasured suffix receives closure credit. Its final audit can reuse these exact capsules.\n'
  with locked(ROOT)as phase:
   analysis.write_text(text)
   status=ROOT/'experiments/wk-whole-kernel/STATUS.md';lines=status.read_text().splitlines()
   for i,line in enumerate(lines):
    if line.startswith('Current emitted closure:'):lines[i]='Current emitted closure: [prefix artifact audit](open-image/'+source.name+'/'+out.name+'/analysis.md):'+str(c['current_emitted_closures'])+' closures from'+str(c['published_originals'])+' measured names;'+str(c['reused_same_receipt_closures'])+' exact reuse/'+str(c['freshly_audited_emitted_closures'])+' fresh host audits,0newKVM/links. Source andlinked-artifact closure remain unproved. Prior full census1599;different prefix,not a loss.'
   status.write_text('\n'.join(lines)+'\n');submit_locked(ROOT,phase,[*out.glob('*.csv'),analysis,status,Path(__file__)],note='WK prefix emitted-closure audit:'+str(c['current_emitted_closures'])+' closures/'+str(c['published_originals'])+' measured;'+str(c['reused_same_receipt_closures'])+' exact proof reuses/'+str(c['freshly_audited_emitted_closures'])+' fresh host graph audits;0neworiginalsource compiles/KVM/links. Real global bodies/actual KVM receipts,source andlinked-artifact equivalence separate;final epoch canreuse capsules.')
  matched_prefix(source,out,previous)
  print(json.dumps(result),flush=True)
 except Exception:
  raw.mkdir(parents=True,exist_ok=True);message=traceback.format_exc();(raw/'driver-failure.log.gz').write_bytes(gzip.compress(message.encode(),mtime=0))
  with locked(ROOT)as phase:
   analysis.write_text(analysis.read_text()+'\nActual host audit stopped:`'+message.strip().splitlines()[-1].replace('`','')+'`. Failure receipt iscompressed under this raw directory;no pending proof iscredited.\n');submit_locked(ROOT,phase,[analysis,Path(__file__)],note='WK prefix artifact audit host stop retained;no unexecuted proof,neworiginal compile/KVM/link credited.')
  raise

if __name__=='__main__':main()
