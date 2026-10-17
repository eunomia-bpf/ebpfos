#!/usr/bin/env python3
"""Read RT's completed shared-object guest; do not relabel observer samples."""
from pathlib import Path
import argparse,collections,csv,gzip,io,json,math,statistics
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def rows(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def write(name,data):
 with (HERE/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=ROOT/'results/rt-scheduler-switch-20261015-05');p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);counts=[];timings=[];summaries={}
 for arm in ['native','compiled']:
  path=a.raw/('entry-kvm-01-'+arm)/arm;summary=json.loads(gzip.decompress((path/'summary.json.gz').read_bytes()));summaries[arm]=summary;assert summary['errors']==0;assert gzip.decompress((path/'controller.rc.gz').read_bytes()).strip()==b'0';assert all(gzip.decompress((path/(n+'.gz')).read_bytes()).strip()==b'tsc' for n in ['clock-before','clock-after']);samples=rows(path/'timing.csv.gz');groups=collections.defaultdict(list);counters={}
  for r in samples:
   key=(r['function'],r['cpu']);current=tuple(int(r[k]) for k in ['total','omitted','open_depth']);assert key not in counters or counters[key]==current;counters[key]=current
   if r['ns']:groups[r['function']].append(int(r['ns']))
  for name in sorted({r['function'] for r in samples}):
   v=sorted(groups[name]);c=[value for (n,cpu),value in counters.items() if n==name];timings.append(dict(arm=arm,function=name,binding_candidates=summary['cells'],retained_samples=len(v),p50_ns=statistics.median(v) if v else '',p99_ns=v[math.ceil(.99*len(v))-1] if v else '',maximum_ns=max(v) if v else '',completed=sum(x[0] for x in c),omitted=sum(x[1] for x in c),open_depth=sum(x[2] for x in c),same_inputs_recorded=0,body_fixture_interval=0))
  counts += [dict(arm=arm,measure=k,value=v) for k,v in dict(declared_bindings=summary['cells'],observers=summary['observers'],controller_errors=summary['errors'],functions_with_retained_samples=sum(bool(v) for v in groups.values()),cpu_slots_with_open_depth=sum(x[2]!=0 for x in counters.values()),actual_clock='tsc').items()]
 journal=rows(a.raw/'entry-kvm-01-compiled/compiled/journal.csv.gz');selected=[r for r in journal if not r['step'].startswith('prepare-only-') and r['step'] not in ['entry-bytes','close-unpublished']];assert any(r['step']=='open-compatible-set' and r['result']=='0' for r in selected);counts.append(dict(arm='compiled',measure='successful_individual_preparations',value=sum(r['step'].startswith('prepare-only-') and r['result']=='0' for r in journal)))
 write('rt-readback-counts.csv',counts);write('rt-readback-timing.csv',timings);write('rt-readback-journal.csv',selected)
 (a.out/'receipt.json.gz').write_bytes(gzip.compress(json.dumps(dict(raw=str(a.raw),summaries=summaries,execution='RT guest readback only; no new KVM run',claimed_epoch_drain=False,same_input_timing=False)).encode()));source=ROOT/'kernel/kernel/ebpfos/function_entries.c'
 if source.exists():(a.out/'current-uncommitted-entry-draft.c.gz').write_bytes(gzip.compress(source.read_bytes()))
 print('RT completed guest: compiled bindings',summaries['compiled']['cells'],'distinct sampled functions',sum(r['arm']=='compiled' and r['retained_samples']>0 for r in timings));print('Observer samples have no per-call input snapshots; whole-call epoch drain not established')
if __name__=='__main__':main()
