"""Publish checked completed prefixes; retain all pending and refused attempts."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from runtime.measurement import table_rows
from report import report
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from publication import locked,submit_locked

def main():
 state_path=ROOT/'.build/wk-whole-kernel/sqlite-cli-current.json';s=json.loads(state_path.read_text());raw=Path(s['raw']);work=Path(s['build'])
 out=HERE/'measurement-readback';result=report(raw,out,work/'report-view');decisions=table_rows(out,'measurement-decisions')
 priced=[r for r in decisions if r['arm'].startswith('priced')]
 lines=[]
 for d in priced:
  app=next(r for r in table_rows(out,'application-summary')if r['arm']==d['arm']and r['workload']=='sqlite-scan')
  lookup=next(r for r in table_rows(out,'application-summary')if r['arm']==d['arm']and r['workload']=='sqlite-lookup')
  ordinary=next(r for r in table_rows(out,'application-summary')if r['arm']==d['arm']and r['workload']=='ordinary-mmap')
  lines.append('|'+d['arm']+'|'+f"{float(app['conservative_gain_percent']):+.3f}%"+'|'+d['wins']+'/32|'+('keep'if d['keep']=='1'else'rollback')+'|'+f"{int(d['charged_cost_ns'])/1e9:.3f}s / {float(d['projected_credit_ns'])/1e9:.3f}s"+'|'+f"{float(lookup['proposal_over_native']):.3f}×"+'|'+f"{float(ordinary['original_over_native']):.3f} / {float(ordinary['proposal_over_native']):.3f}×"+'|')
 body=f'''<!-- CLI RESULTS -->
## Checked current measurement

Completed primary boots:{result['boots']}/6;**{result['jobs']:,} exact-output jobs**,{result['scan_connections']:,} scan connections,{result['lookup_queries']:,} indexed queries,{result['ordinary_mapping_cycles']:,} ordinary mapping cycles ({result['ordinary_syscalls']:,} syscalls). Counted/native control prices remain separate fromthe probe-free priced arms. [Every job anddecision](measurement-readback/measurement-runs.csv),[functional totals](measurement-readback/functional.csv),[future choices](measurement-readback/future.csv).

| Probe-free copy | Conservative scan gain | Wins | Decision | Charged / projected credit | Lookup/native | Ordinary unchanged / policy/native |
|---|---:|---:|---|---:|---:|---:|
{chr(10).join(lines) if lines else '| pending | pending | pending | pending | pending | pending | pending |'}

Scan andlookup prices are complete CLI subprocess windows. Ordinary prices are matched128-cycle mmap/read/munmap loop medians (256syscalls),including user loop andclock;they are not application orbinding-only gains. [All32 contrasts perarm/workload](measurement-readback/matched-pairs.csv),[summary](measurement-readback/application-summary.csv),[selection API](measurement-readback/measurement-command-costs.csv),[study cost](measurement-readback/study-cost.csv). Both real candidate loads pass ineach compiled boot. Aggregate removable counts include non-application entries andcannot establish per-job/PID lifetime orcandidate-version engagement. No per-process claim follows. [Loads](measurement-readback/loads.csv),[aggregate counts](measurement-readback/global-counts.csv).

{('Allsix primary boots are complete;allthree predeclared probe-free copies andtheir fullfuture workloads are retained.'if result['boots']==6 else 'The remaining primary arms are pending;this prefix is not the completed study.')}
<!-- END CLI RESULTS -->
'''
 p=HERE/'analysis.md';text=p.read_text();start='<!-- CLI RESULTS -->';end='<!-- END CLI RESULTS -->'
 if start in text:text=text[:text.index(start)]+text[text.index(end)+len(end):]
 text=text.rstrip()+'\n\n'+body
 if priced:text=text.replace('Primary application pricing remains pending;no benefit,keep ornew name isclaimed.','Probe-free primary prices anddecisions are reported below;no new source target orlinked name isclaimed.')
 p.write_text(text)
 with locked(ROOT)as phase:
  pending=json.loads(phase.read_text()).get('paths',{});removed=[n for n in pending if n.startswith(str(HERE.relative_to(ROOT))+'/')and n.endswith('.csv')and not(ROOT/n).exists()]
  paths=[str(p.relative_to(ROOT))for p in HERE.rglob('*')if p.is_file()and '__pycache__'not in p.parts]
  submit_locked(ROOT,phase,paths,removed=removed,note=f"WK checked packaged SQLite global prefix:{result['boots']}/6 primary KVM,{result['jobs']} exact-output jobs;{len(priced)} priced copies/{result['keeps']} keeps. Real mmap source/global loads checked;two task/native-export refusals retained andcharged;no per-process/private-selection claim,new source target orlinked name. Complete application,lookup negative,ordinary-loop andAPI costs remain separate.")
 s['phase']='six global primary KVM/all outputs anddecisions checked;replay pending'if result['boots']==6 else'checked global primary prefix;remaining arms pending';s['completed_boots']=result['boots'];state_path.write_text(json.dumps(s));print(json.dumps(result),flush=True)

if __name__=='__main__':main()
