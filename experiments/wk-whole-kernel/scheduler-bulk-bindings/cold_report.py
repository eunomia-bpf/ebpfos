#!/usr/bin/env python3
"""Read real unpublished journal outcomes; eligibility is not linking."""
from pathlib import Path
from collections import Counter
import argparse,csv,gzip,io,json,re,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from subprograms import source_name

def rows(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(out,name,data):
 with(out/(name+'.csv')).open('w')as f:
  q=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');q.writeheader();q.writerows(data)
 assert(out/(name+'.csv')).stat().st_size<=1000000

def collect(raw,plans):
 arm=raw/'cold-entries';result=[];checks=[];bodies=[]
 linkage={r['function']:r for r in csv.DictReader((HERE/'cold-body-linkage.csv').open())}
 for clock in ['clock-before','clock-after']:assert gzip.decompress((arm/(clock+'.gz')).read_bytes()).strip()==b'tsc'
 for i,plan in enumerate(plans):
  scope=arm/('entry-'+str(i));rc=int(gzip.decompress((arm/('controller-'+str(i)+'.rc.gz')).read_bytes()))
  for copy in ['first','second','manager']:
   r=json.loads(gzip.decompress((scope/(copy+'.json.gz')).read_bytes()));assert r['rc']==0
   text=gzip.decompress((scope/(copy+'.verifier.gz')).read_bytes()).decode()
   assert re.search(r'processed \d+ insns \(limit 1000000\)',text),copy
   if copy!='manager':
    exported=[r for r in rows(scope/'exports.csv.gz')if r['version']==('1'if copy=='first'else'2')]
    assert len(exported)==25 and plan['function']in {r['function']for r in exported}
    for entry in exported:
     body=entry['function'];record=linkage[body];assert record['type_id']==entry['btf_id']and record['linkage']=='1'
     bodies.append(dict(function=plan['function'],copy=copy,body=source_name(body)or body,btf_type_id=entry['btf_id'],verdict='admitted',basis='complete real-body load admitted; actual ELF BTF linkage global; statistics-only log'))
  journal=rows(scope/'journal.csv.gz');assert all(r['transport_rc']=='0'for r in journal)
  invalid=journal[0];assert invalid['step']=='invalid-function'and int(invalid['result'])<0 and invalid['active_version']==invalid['descriptor']=='-1'
  opened=journal[1];assert opened['step']=='open';cold=int(opened['result']);eligible=cold==0
  if eligible:
   assert rc==0 and len(journal)==3 and opened['active_version']=='0'and int(opened['descriptor'])>=0
   closed=journal[2];assert closed['step']=='close-prepared-set'and closed['result']=='0'and closed['active_version']==closed['descriptor']=='-1'
  else:assert rc==8 and len(journal)==2 and cold==-95 and opened['active_version']==opened['descriptor']=='-1'
  result.append(dict(function=plan['function'],controller_rc=rc,first_complete_real_body_load_admitted=True,second_complete_real_body_load_admitted=True,cold_journal_rc=cold,eligible=eligible,journal_closed=eligible,entries_published=0,entries_executed=0,new_link_credit=0,cause=''if eligible else'entry_context: bare native entry closure unsupported',owner=''if eligible else'P/RT',source_scope=str(scope.relative_to(ROOT))))
  checks.append(dict(function=plan['function'],invalid_function_refused=True,no_published_state=True,successful_journal_closed=eligible,failed_journal_retains_no_descriptor=not eligible,new_KVM_calls_in_reader=0))
 assert len(result)==18
 return result,checks,bodies

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--plans',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();data=a.plans.read_bytes();plans=json.loads(gzip.decompress(data)if a.plans.suffix=='.gz'else data);result,checks,bodies=collect(a.raw.resolve(),plans);a.out.mkdir(parents=True,exist_ok=True)
 write(a.out,'cold-functions',result);write(a.out,'cold-checks',checks);write(a.out,'cold-per-subprogram',bodies)
 classes=Counter(r['cause']for r in result if not r['eligible'])
 ranked=[dict(cause=c,functions=n,owner='P/RT')for c,n in sorted(classes.items(),key=lambda x:(-x[1],x[0]))]
 ranked.extend(dict(cause=c,functions=0,owner=o)for c,o in [('assembly: inline asm','P'),('codegen: unimplemented opcode','U'),('dependency not compiled','P/U/V/SC')]);write(a.out,'cold-classes',ranked)
 write(a.out,'cold-blocking-callees',[dict(callee='<none observed uncompiled>',functions_blocked=0,scope='Complete real-body component loads admit; cold context refusals remain separate')])
 print(json.dumps(dict(functions=len(result),eligible=sum(r['eligible']for r in result),context_refused=sum(not r['eligible']for r in result),body_records=len(bodies),new_links=0,new_KVM_calls_in_reader=0)))
if __name__=='__main__':main()
