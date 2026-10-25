"""Continue only untouched predeclared copies after a retained owner interruption."""
from pathlib import Path
import gzip,json,os,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/sqlite-scan-heavy-agent-current.json'
sys.path[:0]=[str(ROOT),str(ROOT/'tools/eval/whole_image')]
from runtime.measure.measurement import table
from publication import locked,submit_locked

def main():
 s=json.loads(STATE.read_text());raw,work=Path(s['raw']),Path(s['build'])
 assert s['phase']=='driver disappeared with partial pair; no automatic repeat' and s['rc']==1
 assert not s.get('interrupted_primary') and not(raw/'priced-1-exit.json.gz').exists()
 assert not(raw/'priced-2').exists() and not(raw/'priced-3').exists()
 known=[3400914,3400916,3400917,3400994]
 assert all(not(Path('/proc')/str(pid)).exists()for pid in known)
 now=time.monotonic_ns();old=s['charged_preparation_ns']
 record=dict(observed_UTC=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),missing_PIDs=known,exit_receipt_observed=False,priced_pairs_completed=0,partial_pair='priced-1',partial_KVM_boots=1,signal='unknown',cause='unknown; no matching process-exit evidence',cgroup_memory_events=Path('/sys/fs/cgroup/memory.events').read_text(),previous_cumulative_oom_kill=28,previous_cumulative_group_kill=0,original_pre_primary_charge_ns=old,remaining_pre_primary_charge_ns=now-s['started_monotonic_ns'],clock='CLOCK_MONOTONIC',wall_scope='elapsed whole current study prefix, including lost primary attempt and recovery; not exact disappeared-process runtime',remaining_predeclared=['priced-2','priced-3'],partial_repeated=False)
 (raw/'owner-interruption.json.gz').write_bytes(gzip.compress(json.dumps(record).encode(),mtime=0))
 for source in [work/'priced-1-runtime/native-guest/serial.log',work/'priced-1-runtime.log']:
  (raw/(source.parent.name+'-'+source.name+'.gz')).write_bytes(gzip.compress(source.read_bytes(),mtime=0))
 table(HERE,'owner-interruption',[dict(observed_UTC=record['observed_UTC'],missing_PIDs=','.join(map(str,known)),exit_receipt_observed=0,primary_pair='priced-1',observed_KVM_boots=1,price_credit=0,cause=record['cause'],oom_kill=28,oom_group_kill=0,remaining_pre_primary_charge_ns=record['remaining_pre_primary_charge_ns'],partial_repeated=0,remaining_predeclared='priced-2;priced-3')])
 s.update(interrupted_primary=['priced-1'],original_charged_preparation_ns=old,charged_preparation_ns=record['remaining_pre_primary_charge_ns'],remaining_pre_primary_monotonic_ns=now,phase='interrupted first copy retained; only untouched fixed copies pending');s.pop('rc',None);STATE.write_text(json.dumps(s))
 text='\nThe first primary owner chain disappears before an exit receipt: [interruption evidence](owner-interruption.csv), raw `'+str(raw.relative_to(ROOT))+'/owner-interruption.json.gz`. The driver/runtime/QEMU PIDs are absent, the partial serial contains only boot transport text, and cumulative cgroup OOM kills remain28/group kills0, as before. No matching exit/signal establishes a cause. This is1 observed KVM boot,0 completed priced pairs; no gain, rollback, future-job completion or verifier failure is inferred. The partial `priced-1` copy is never repeated. Only untouched predeclared `priced-2` and `priced-3` proceed under a detached owner. Their fixed inputs,32 blocks,5%/24-win gates,10000 actual future pairs,deadline and limits remain. Their known fee now charges the entire elapsed current prefix—including the lost attempt and recovery—once, '+f'{record["remaining_pre_primary_charge_ns"]/1e9:.3f}'+'s before any of those timings;the original779.467s fee remains recorded. The result can at most report2/3 completed copies,never three.\n'
 with locked(ROOT)as phase:
  p=HERE/'analysis.md';p.write_text(p.read_text()+text)
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';lines=status.read_text().splitlines()
  for i,line in enumerate(lines):
   if line.startswith('**Latest application proposal:**'):lines[i]='**Latest application proposal:** [32scan/100lookup SQLite](../eval/sqlite-scan-heavy-agent-20261019/analysis.md): counted pair passes;first primary owner disappeared without exit,0price credit. Only untouched copies2/3 proceed;lost attempt/recovery fully charged before them. Fixed32blocks/10000futurepairs,0newtargets/names;no gain claimed.'
  status.write_text('\n'.join(lines)+'\n');submit_locked(ROOT,phase,[p,status,HERE/'owner-interruption.csv',Path(__file__),HERE/'drive.py',HERE/'watch.py',HERE/'complete.py',HERE/'summarize.py',HERE/'replay.py',ROOT/'experiments/eval/sqlite-process-agent-20261019/report.py'],note='WK owner interruption retained: first SQLite primary has no exit/output credit and is not repeated; only untouched fixed copies2/3 proceed detached. Their fee includes whole lost-attempt/recovery prefix;no threshold,horizon orverifier changes.')
 print(json.dumps(record),flush=True)

if __name__=='__main__':main()
