#!/usr/bin/env python3
"""Reconcile the host prediction with P's independently pushed KVM journals."""
from pathlib import Path
import csv,gzip,hashlib,io,json
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
def read(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def write(name,rows):
 with (HERE/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def main():
 raw=ROOT/'results/p-entry-callbacks-20261015';out=ROOT/'results/proto-sched-callback-layout-20261015-01/followup-20261015';out.mkdir(exist_ok=True);receipt=[];sides={};counts={}
 for side,where in [('before','before/before'),('after','controlled/controlled')]:
  path=raw/where;rs=read(path/'journal.csv.gz');summary=json.loads(gzip.decompress((path/'summary.json.gz').read_bytes()));assert gzip.decompress((path/'preflight.rc.gz').read_bytes()).strip()==b'0';assert summary['selected']==111 and summary['active']==0
  assert all(r['transport_rc']=='0' for r in rs);assert {r['step'] for r in rs if not r['step'].startswith('prepare-only-')}=={'close-unpublished','open-compatible-set','close-compatible-set'}
  assert all(r['result']=='0' and r['active_version']=='0' for r in rs if r['step']=='open-compatible-set');sides[side]={r['step'][13:]:r for r in rs if r['step'].startswith('prepare-only-')};assert len(sides[side])==111
  for name in ['journal.csv.gz','summary.json.gz','preflight.rc.gz']:
   p=path/name;receipt.append(dict(path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
  assert sum(r['result']=='0' for r in sides[side].values())==summary['prepared'];counts[side]=summary
 original=list(csv.DictReader((HERE / 'findings.csv').open()));predicted={r['function'] for r in original if r['mode']=='strict_prototype_model' and r['compatible']=='1'};advanced={n for n,r in sides['after'].items() if r['result']=='0' and sides['before'][n]['result']!='0'};assert advanced==predicted and len(advanced)==23
 assert {n for n,r in sides['after'].items() if r['result']!='0'}=={'get_avenrun'};assert not any(r['result']!='0' and sides['before'][n]['result']=='0' for n,r in sides['after'].items())
 write('followup.csv',[dict(function=n,before_result=sides['before'][n]['result'],after_result=sides['after'][n]['result'],predicted_advance=int(n in predicted),actual_advance=int(n in advanced)) for n in sorted(sides['before'])]);write('followup-counts.csv',[dict(measure=k,value=v) for k,v in dict(P_KVM_candidates=111,P_before_prepared=counts['before']['prepared'],P_after_prepared=counts['after']['prepared'],P_new_compatible=23,matching_model_predictions=23,P_after_refused=1,P_after_active=0,new_PX2_KVM_runs=0).items()]);(out/'readback.json.gz').write_bytes(gzip.compress(json.dumps(dict(summaries=counts,borrowed_records=receipt,predicted_names=sorted(predicted),actual_advanced_names=sorted(advanced))).encode()));(out/'followup.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print('P KVM preparation 87 -> 110; all 23 predictions match; active=0; no PX2 guest rerun')
if __name__=='__main__':main()
