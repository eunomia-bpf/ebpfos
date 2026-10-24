#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Extract the rejected compiler packet-input trial; raw KVM logs stay in results."""
from pathlib import Path
import collections,csv,gzip,json
ROOT=Path(__file__).resolve().parents[3]
RAW=ROOT/'results/p-packet-address-context-20261022'
OUT=Path(__file__).resolve().parent
def read(path):return json.loads((RAW/path).read_text())
def message(row):return row.get('load_verifier_message')or row.get('verifier_message')or''
def stop(row):return row.get('load_verifier_class')or row.get('verifier_class')or row.get('verification')
def nullable(row):return 'mem_or_null'in message(row)or'trusted_ptr_or_null_'in message(row)
def main():
 result=read('measurement-summary.json');metrics=result['metrics'];plan=read('plan.json');changes=read('linked-comparison.json')
 assert metrics['retained']==dict(closure_complete=3235,named=3386)
 assert all(metrics[arm]['closure_complete']==3235 and metrics[arm]['named']==3386 for arm in ['before','after'])
 assert not result['gains']and not result['losses']
 assert read('retained-disposition.json')['installed']is False
 census=[x.split('\t')for x in(RAW/'filtered-whole.tsv').read_text().splitlines()]
 assert len(census)==116 and len({x[1]for x in census})==56
 assert len((RAW/'whole-census.tsv').read_text().splitlines())==3497
 assert sum(x['changed']for x in changes)==20 and len(plan['selected'])==58
 before={x['function']:x for x in read('before/verdicts.json')};after={x['function']:x for x in read('after/verdicts.json')}
 assert len(before)==len(after)==58 and set(before)==set(after)
 assert sum(x.get('admitted',False)for x in before.values())==sum(x.get('admitted',False)for x in after.values())==17
 assert sum('rc'in x for x in before.values())==sum('rc'in x for x in after.values())==51
 leaves={n for n in before if nullable(before[n])and not nullable(after[n])}
 assert leaves=={'regex_match_glob','glob_match_len'}
 appears={n for n in before if not nullable(before[n])and nullable(after[n])}
 assert appears=={'netdev_bits','address_val','time_and_date','flags_string'}
 rows=[];prefix='results/p-packet-address-context-20261022/'
 def add(kind,name,before='',after='',detail='',evidence=''):
  rows.append(dict(kind=kind,name=name,before=before,after=after,detail=detail,evidence=prefix+evidence))
 for name,value in [('complete_closures',3235),('admitted_original_bodies',3386),('compiled_originals',15341),('image_originals',20965)]:
  add('whole_image',name,value,value,'Paired fresh relinks; retained production remains unchanged.','measurement-summary.json')
 add('scope','compiled_units_scanned',15341,15341,'Read-only C++ LLVM census; 3497 packet/address edges in 2006 units, narrowed to 116 candidates in 56 units.','whole-census.tsv')
 add('scope','paired_root_relinks',58,58,'51 objects and seven link refusals in each arm; same retained source-unit bank.','plan.json')
 add('scope','changed_ELF_objects',0,20,'Ordinary LLVM inlining plus SROA/InstCombine/DCE and existing complete-read-graph proof; no source prototype or NULL assumptions changed.','linked-comparison.json')
 add('scope','original_unit_recompilations',0,0,'All original compiled input units and objects remain retained.','plan.json')
 add('scope','admitted_selected_bodies',17,17,'These are independent body verdicts within rejected whole programs, not successful whole-program loads.','before/verdicts.json;'+prefix+'after/verdicts.json')
 add('scope','whole_program_admissions',0,0,'Every whole-program attempt retains a real refusal.','before/verdicts.json;'+prefix+'after/verdicts.json')
 for arm,fresh,reused in [('before',43,8),('after',12,39)]:
  add('KVM_admission_attempts',arm,'',fresh,'Fresh JSON/verifier/libbpf triplets; '+str(reused)+' identical ELF/field-contract receipts reused.','verify-whole.log')
 for arm in ['before','after']:
  for name,count in sorted(metrics[arm]['stops'].items()):add('first_stops',arm+':'+name,'',count,'Complete fixed selected cohort, including link and loader failures.',arm+'/verdicts.json')
 for ident,root,caller,callee,count in census:add('candidate',root,'',count,json.dumps(dict(id=int(ident),caller=caller,callee=callee)),'filtered-whole.tsv')
 change_by={x['function']:x for x in changes}
 for n in sorted(before):
  b,a=before[n],after[n];detail=dict(id=a['id'],before_message=message(b),after_message=message(a),before_rc=b.get('rc'),after_rc=a.get('rc'),before_admitted=b.get('admitted'),after_admitted=a.get('admitted'),ELF_changed=change_by[n]['changed'],compiler_log=change_by[n]['log'])
  add('root',n,stop(b),stop(a),json.dumps(detail),'before/verdicts.json;'+prefix+'after/verdicts.json')
 for n in sorted(leaves):add('nullable_stop_cleared',n,stop(before[n]),stop(after[n]),'Still rejected; no admission or complete-closure credit.','after/verdicts.json')
 for n in sorted(appears):add('later_nullable_stop_exposed',n,stop(before[n]),stop(after[n]),'Real progress past prototype parsing exposes an existing memory obligation.','after/verdicts.json')
 for arm in ['before','after']:
  state=read(arm+'-image-state.json');count=sum(nullable(x)for x in state if not x.get('admitted'))
  assert count=={'before':194,'after':196}[arm]
  add('whole_image_first_stops',arm+':nullable_pointer','',count,'Retained baseline has 192; the fresh baseline exposes two further stops. Trial then clears two and exposes four. This is not an admission change.',arm+'-image-state.json')
 add('execution','native_eBPF_pairs',0,0,'Load/admission experiment only; no original execution or differential claim.','retained-disposition.json')
 add('verifier_scope','configured_image','','Linux 7.1.8 #10','Existing MAX_SUBPROGS=2048 versus upstream 256; upstream-stock admission remains open. No image, kernel, verifier or budget changes.','before/kvm')
 add('disposition','product_change','','not installed','No verified gain; frozen trial source and binaries retained for diagnosis.','retained-compiler')
 add('publication','separate commit and push','','blocked','Existing .git/index.lock; AGENTS.md requires waiting/retrying. No lock removed.','publication-final.log')
 with(OUT/'comparison.csv').open('w',newline='')as f:
  writer=csv.DictWriter(f,fieldnames=['kind','name','before','after','detail','evidence']);writer.writeheader();writer.writerows(rows)
 assert(OUT/'comparison.csv').stat().st_size<=1_000_000
 (OUT/'analysis.md').write_text('The generic packet-input trial gains **0 complete closures: 3,235 → 3,235**, with **3,386 admitted original bodies** unchanged. A C++ scan finds 116 candidate calls in 56 units; 116 paired root relinks produce 102 objects, of which 20 change. KVM clears two nullable-pointer stops into loop/complexity failures and four prototype refusals into nullable-memory errors; none admits. No product change is retained and no execution pairs are claimed. Raw: `results/p-packet-address-context-20261022/`. The configured image retains its legacy budget, so upstream-stock admission remains open; publication is blocked by the existing Git index lock. [CSV](comparison.csv).\n')
 print(json.dumps(dict(rows=len(rows),bytes=(OUT/'comparison.csv').stat().st_size,closure_gain=0,named_gain=0,fresh_KVM_attempts=55)))
if __name__=='__main__':main()
