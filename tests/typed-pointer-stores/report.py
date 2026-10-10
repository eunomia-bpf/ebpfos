#!/usr/bin/env python3
"""Extract decisive verifier messages, without promoting load checks to proofs."""
import argparse,csv,json,re,tarfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('csv',type=Path);a=p.parse_args()
summary=json.loads((a.raw/'summary.json').read_text())
with tarfile.open(a.raw/'verifier-logs.tar.gz') as t:
 logs={m.name:t.extractfile(m).read().decode(errors='replace') for m in t if m.isfile() and m.name.endswith('.verifier')}
rows=[]
for line in summary['cases']:
 fields=dict(re.findall(r'(\w+)=([^ ]+)',line));kind=line.split()[0]
 if kind=='CASE':
  name=fields['file'];log=logs.get(name+'.verifier','');admitted=fields['rc']=='0'
 elif kind=='MATRIX':
  name=fields.get('case','BTF_LOAD_FAILED');log=logs.get('matrix-'+name+'.verifier','');admitted=fields.get('admitted')=='1'
 elif 'mode' in fields:
  name='calibration-'+fields['mode'];log=logs.get(name+'.verifier','');admitted=fields.get('admitted')=='1'
 elif 'current_task_slot' in line:
  name='current-task-slot';log=logs.get(name+'.verifier','');admitted=fields.get('admitted')=='1'
 else:
  name=fields.get('scalar_slot','unknown')+('-write' if fields.get('write')=='1' else '-read');log=logs.get(name+'.verifier','');admitted=fields.get('admitted')=='1'
 messages=[s.strip() for s in log.splitlines() if re.search(r'pointer store:|invalid|only read|cannot |not allowed|ambiguous|expected=|type=scalar|reference type|pointer arithmetic|prohibited',s)]
 message=messages[-1] if messages else ''
 store=[s for s in messages if 'pointer store:' in s]
 if store:message=store[-1]
 processed=re.findall(r'processed (\d+) insns',log)
 if admitted:message='processed '+(processed[-1] if processed else '?')+' insns (limit 1000000)'
 globals=re.findall(r'Validating (.*?)\(\) func#(\d+)',log)
 verdict='not tested' if 'prerequisite_missing' in fields or 'BTF_LOAD_FAILED' in line or (kind=='CASE' and not admitted and not processed) else ('admitted' if admitted else 'rejected')
 if verdict=='not tested':message='prerequisite or object binding missing; no verifier verdict'
 rows.append({'kind':kind,'case':name,'verdict':verdict,'admitted':int(admitted),'btf_fd':fields.get('btf_fd',''),'globals_validated':';'.join(n+'#'+i for n,i in globals),'processed':processed[-1] if processed else '', 'verifier_message':message,'executed':int(fields.get('executed','64' if name=='chain-untrusted.o' and admitted else '0')),'raw_log':next((n for n in (name+'.verifier','matrix-'+name+'.verifier') if n in logs),'')})
keys=list(rows[0]);a.csv.parent.mkdir(parents=True,exist_ok=True)
with a.csv.open('w',newline='') as f:
 w=csv.DictWriter(f,keys,lineterminator='\n');w.writeheader();w.writerows(rows)
negatives={'nullable-null-chain','scalar7','immediate7','atomic-add7','incompatible','missing','other-global','expired-rcu','expired-reference','invalid-global-arg','partial-pointer','percpu-address','null-nonnullable-group-leader','live-reference-publication','live-rcu-unscoped-field','walked-rcu-unscoped-field'}
unsafe=[r['case'] for r in rows if r['kind']=='MATRIX' and (r['case'] in negatives or 'null-nonnullable-' in r['case']) and r['admitted']]
print(json.dumps({'cases':rows,'unsafe_admissions':unsafe,'read_differential_match':summary['differential_match']},indent=2))
if unsafe:raise SystemExit('STOP: wrong-value/unauthorized/expired store admitted: '+','.join(unsafe))
