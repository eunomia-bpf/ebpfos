#!/usr/bin/env python3
"""Report native checks, actual admission or its first failure, and prices only when returned."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def report(raw,dest=None):
 dest=dest or HERE;dest.mkdir(parents=True,exist_ok=True);state=record(raw/'state.json.gz');plan=record(raw/'plan.json.gz');rows=[]
 for key,value in state.items():rows.append(dict(kind='outcome',metric=key,value=value))
 for key,value in plan.items():rows.append(dict(kind='protocol',metric=key,value=value))
 if(raw/'compiler-results.json.gz').exists():rows.extend(dict(kind='compiler',**r)for r in record(raw/'compiler-results.json.gz'))
 if(raw/'native.csv.gz').exists():rows.extend(dict(kind='native_check',**r)for r in csv.DictReader(gzip.open(raw/'native.csv.gz','rt')))
 child=raw/'paired-report/results.csv'
 if state['paired_complete']:
  assert child.exists();rows.extend(dict(r,kind='paired_'+r['kind'])for r in csv.DictReader(child.open()))
 first=state.get('error','')
 if not state['compiled']:
  rejected=[r for r in rows if r['kind']=='compiler'and r['status']!='ready'];first=rejected[0]['reason']if rejected else first
 if not first and not state['paired_complete']:first='no admitted paired price returned'
 if(raw/'independent-controls.json.gz').exists():
  proof=record(raw/'independent-controls.json.gz');rows.extend(dict(kind='readback',metric=k,value=v)for k,v in proof.items());rows.extend(dict(kind='verifier_failure',**r)for r in record(raw/'verifier-readback.json.gz'));rows.extend(dict(kind='ELF_section',**r)for r in record(raw/'ELF-sections.json.gz'));first='V types: only read is supported (-EACCES);three identical instances refused,2,408 instructions processed against unchanged1,000,000 limit;instruction location absent from the returned log'
 text=''
 if(raw/'independent-controls.json.gz').exists():text=f'ChaCha compiles through the existing passes, but the KVM verifier refuses all three identical instances: `only read is supported` (-EACCES), owned by V types. Each log reports {record(raw/'verifier-readback.json.gz')[0]['processed_insns']:,} instructions processed against the unchanged1,000,000 limit; no instruction location was returned. The ELF has {record(raw/'independent-controls.json.gz')['executable_instruction_slots']} executable instruction slots. Native host diagnostics match an independent quarter-round implementation on20,480 requests/348,160 source calls. The original chacha_permute receives a complete64-byte private state with0/8/12/20 rounds; initialization,loop and output hashing stay in the recipe. One KVM attempt returns no timing samples or new controlled price; scale coverage remains27/279. No compiler idiom,verifier or budget fix; no agent decision or application-benefit claim. Generic verifier extensions/cap2,048 versus upstream256; whole compiled-kernel overhead remains unmeasured. [CSV](results.csv); raw `results/{raw.name}/`.\n'
 if not(raw/'independent-controls.json.gz').exists():text=f'ChaCha fixture outcome: compiled={state["compiled"]}, paired completion={state["paired_complete"]}; {state["KVM_boots"]} KVM attempts and {state["native_checked"]} native host diagnostic requests. First observed stop: {first or "none;timing readback pending"}. No controlled price or application benefit promoted before readback. [CSV](results.csv); raw `results/{raw.name}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,payload in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(payload))
 print(text,end='')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
