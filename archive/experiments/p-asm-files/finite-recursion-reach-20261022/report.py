#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Extract constant-recursion reach, prototype refusals and semantic controls."""
from pathlib import Path
import collections,csv,gzip,json
ROOT=Path(__file__).resolve().parents[3];RAW=ROOT/'results/p-finite-recursion-reach-20261022';OUT=Path(__file__).resolve().parent

def read(path):return json.loads((RAW/path).read_text())
def stop(x):return x.get('load_verifier_class') or x.get('verifier_class') or x.get('verification','unmeasured')
def message(x):return x.get('load_verifier_message') or x.get('verifier_message') or ''

def main():
 s=read('measurement-summary.json');b=s['metrics']['before'];a=s['metrics']['after'];rows=[];prefix='results/p-finite-recursion-reach-20261022/'
 assert b['closure_complete']==a['closure_complete']==3248 and b['named']==a['named']==3388 and not s['gains'] and not s['losses']
 def add(kind,name,before='',after='',detail='',evidence=''):rows.append(dict(kind=kind,name=name,before=before,after=after,detail=detail,evidence=evidence))
 for name,x,y in [('complete_closures',3248,3248),('admitted_original_bodies',3388,3388),('compiled_originals',15341,15341),('image_originals',20965,20965)]:add('whole_image',name,x,y,'No new admission or closure. Two original source units are recompiled; original graph and remaining bank retained.',prefix+'measurement-summary.json')
 before={x['function']:x for x in read('before/verdicts.json')};after={x['function']:x for x in read('after/verdicts.json')};assert len(before)==len(after)==17
 for name in sorted(before):
  x,y=before[name],after[name];assert 'recursive call from'in message(x) and stop(y)=='btf_prototype' and "reference type('UNKNOWN ') size cannot be determined"in message(y)
  add('paired_root',name,stop(x),stop(y),json.dumps(dict(id=y['id'],before_rc=x['rc'],after_rc=y['rc'],before_message=message(x),after_message=message(y))),prefix+'before/verdicts.json;'+prefix+'after/verdicts.json')
 for text,n in collections.Counter(message(x)for x in after.values()).items():add('next_refusal',text,'',n,'Reached after finite source recursion is removed; pointer extents remain unproved.',prefix+'after/verdicts.json')
 log=(RAW/'after-prepare.log').read_text().splitlines();edges=[x for x in log if x.startswith('FINITE_RECURSION ')];assert len(edges)==2
 for x in edges:add('source_transform',x,'recursive edge','terminating private body','LLVM clone-and-prune uses literal source arguments, preserves each function type and calling convention, and refuses an available path back to the original.',prefix+'after-prepare.log')
 add('compiler','preparation','skipped in source-ABI preservation mode','same-prototype simplification enabled','ABI-changing preparation remains disabled in that mode. Source argument evaluation and side effects remain present; no execution bound or replacement body.',prefix+'after-prepare.log')
 add('compiler','unit_extraction','generated helper declaration','real private helper body retained','Only compiler-marked terminating copies are followed without --direct-call-closure; ordinary source imports remain declarations.',prefix+'extract-commands.json;'+prefix+'unit-controls/summary.csv')
 for x in read('source-comparison.json'):add('source_pair',x['function'],'fresh baseline','fresh optimized source',json.dumps(x),'results/p-finite-recursion-reach-20261022/source-comparison.json')
 old=read('host-controls/summary.json');assert old['host_pairs']==6144 and old['positive_functions']==7 and old['negative_functions']==7
 add('host_control','constant_recursion',0,6144,'Seven positive and seven refusing functions cover input widths, mutable effects, source cycles, poison control, returned attributes and forbidden call properties; idempotence also checked.',prefix+'host-controls/summary.json;'+prefix+'host-controls/receipts.json')
 controls=list(csv.DictReader((RAW/'unit-controls/summary.csv').open()));assert len(controls)==6
 assert (RAW/'unit-controls/summary.csv').read_bytes()==(RAW/'installed-unit-controls/summary.csv').read_bytes()
 for x in controls:add('extraction_control',x['mode']+':'+x['root'],'',x['pairs'],json.dumps(x),prefix+'unit-controls/summary.csv;'+prefix+'installed-unit-controls/summary.csv')
 assert sum(int(x['pairs'])for x in controls)==4096
 graph=read('graph-summary.json');total=0
 for x in graph:
  assert x['rc']==0
  if x['mode']=='l1':assert x['return_and_all_bytes_equal'];total+=x['cases']
  add('KVM_control',x['function'],x['mode'],x['cases'],json.dumps(x),prefix+'graph-'+x['mode']+'/'+x['function']+'-after.execution;'+prefix+'graph-native/'+x['function']+'-native.execution')
 assert total==4096
 add('execution_scope','semantic_controls','',total,'Generated finite/self-cycle control functions run from unchanged source IR natively in a separate Linux guest and through the normal eBPF pipeline. Return values and the observed mutable global agree. These are compiler controls, not execution of Linux FSE/HUF/ZSTD bodies, whose prototype refusal remains.',prefix+'execution;'+prefix+'graph-summary.json')
 for arm in ['before','after']:
  xs=read(arm+'-image-state.json');m=[message(x)for x in xs if not x['admitted']]
  add('remaining_first_stop','FSE recursion',arm,sum(v.startswith('recursive call from __wk_btf_4653455f726561644e436f756e745f626d6932')for v in m),'Whole-image first diagnostic count.',prefix+arm+'-image-state.json')
  add('remaining_first_stop','map value requires typed pointer',arm,sum(v=='R1 type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_'for v in m),'Largest typed execution-context class stays open.',prefix+arm+'-image-state.json')
 add('compiler_identity','LLVM','','18.1.3','Frozen preceding compiler sources plus finite-recursion preparation and extraction changes; normal eBPF v3 code generation.',prefix+'build-units-final.log')
 add('verifier_scope','canonical_coverage','','Linux 7.1.8 #10','Legacy MAX_SUBPROGS=2048 versus upstream 256; newer global-argument tags missing. Canonical checks are load-only; upstream-stock admission remains open. No image, verifier or budget changes.',prefix+'graph-canonical/command.json')
 add('verifier_scope','separate_execution','','entry-site-image-20261019','Separate image supports SYSCALL TEST_RUN; native and eBPF controls run in distinct guests.',prefix+'graph-l1/command.json')
 add('publication','commit_and_push','','blocked','Existing .git/index.lock; wait/retry only, no lock removed or bypassed.',prefix+'publication-final.log')
 with(OUT/'comparison.csv').open('w',newline='')as f:
  writer=csv.DictWriter(f,fieldnames=['kind','name','before','after','detail','evidence']);writer.writeheader();writer.writerows(rows)
 assert (OUT/'comparison.csv').stat().st_size<=1_000_000
 (OUT/'analysis.md').write_text('Constant-argument recursion now simplifies before ABI lowering, and per-function extraction retains the real terminating helpers. **17 paired KVM relinks** move from recursion rejection to missing pointer-size information; complete closures remain **3,248/20,965 (+0)** and admitted bodies **3,388 (+0)**, with no losses. **10,240 host pairs** and **4,096 separate native/eBPF KVM control comparisons** pass. Linux decompression execution remains blocked at the prototype check; the KVM differentials exercise compiler controls. Raw: `results/p-finite-recursion-reach-20261022/`. Upstream-stock admission remains open; publication is blocked by the existing Git index lock. [CSV](comparison.csv).\n')
 print(json.dumps(dict(rows=len(rows),bytes=(OUT/'comparison.csv').stat().st_size,closure_gain=0,recursion_stops_removed=17,host_pairs=10240,KVM_control_pairs=total)))
if __name__=='__main__':main()
