#!/usr/bin/env python3
"""Retain scope, ranked evidence, clock protocol and compiler identities."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,json,statistics
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
s=importlib.util.spec_from_file_location('report',HERE/'report.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();w=out/'work'
counts=dict(KVM_guests=3,full_object_admissions=16,verifier_refusals=0,host_recognizer_refusals=2,matching_recorded_windows=225600,recorded_timed_calls=2532000,unrecorded_timed_warmup_oracle_preflight_calls=348000,originals=137,support=18,all_functions_including_driver=156,writer_rows=372,retimed_here=5,newly_timed_here=5,historically_timed_current_members=112,untimed_current_members=25,always_trapping_untimed=3,real_entries_added_here=0,RT_separately_active=135,RT_active_logic=93,RT_active_stubs=42,RT_observed=22,latest_WK_225224Z_own_admissions=233,old_linked_members_admitted_latest=131,historically_timed_old_members_admitted_latest=109)
r.write('counts.csv',[dict(measure=k,value=v) for k,v in counts.items()]);names={x['function'] for x in json.loads((w/'native-abi.json').read_text())['functions']};timed={x.split()[1] for x in (w/'names.txt').read_text().splitlines()};table=ROOT/'docs/history/wk-runs/wk-sched-compiler-refresh-20261015T215253Z/functions-01.csv';wk=[dict(function=x['function'],WK_215253Z_own_body_admitted=1,in_RT_linked_object=int(x['function'] in names),timed_here=int(x['function'] in timed)) for x in csv.DictReader(table.open()) if x['own_body_admitted']=='True'];assert len(wk)==234 and sum(x['in_RT_linked_object'] for x in wk)==137;r.write('WK-selection.csv',wk)
rows=[
 dict(priority='1',contributor='code generation for wide division',current_member='cputime_adjust',evidence='../sched-placement-linked-cost/analysis.md',measured_effect='185.63 to28.13ns on small values versus28.13 native; nonzero high half stays slow',compiler_shape='high half zero and divisor nonzero use64-bit divide; guarded32-bit factors with pure scalar outlining; retain wide fallback',scope='earlier121-original object; per-source-call clock pair; not retimed here',limit='input-dependent; no workload weights'),
 dict(priority='2',contributor='repeated arithmetic and per-CPU scan work',current_member='nr_iowait;nr_context_switches;nr_running',evidence='../sched-cpu-sum-loop-cost/comparison.csv',measured_effect='four-CPU sums46-47 to30-31ns versus9.38native; eight CPUs87-88 to54-57 versus15.9native',compiler_shape='common repeated bit-index helper result before inlining; preserve per-CPU lookups and NULL checks',scope='earlier106-original object; one clock pair per window; not retimed here',limit='remaining lookups/checked reads not separately priced'),
 dict(priority='3',contributor='fixed loop and address code',current_member='init_rt_rq',evidence='../sched-initializer-loop-cost/current137-summary.csv',measured_effect='268.60 to242.04ns versus232.19native',compiler_shape='unroll exact100 source iterations; retain all ordered writes and direct bit instructions',scope='same exact137 baseline; separate previous diagnostic image',limit='4250B JIT versus202B; no observed BusyBox calls'),
 dict(priority='4',contributor='inserted checks and object addressing',current_member='task_prio and typed object/global readers',evidence='code.csv;path-summary.csv',measured_effect='task_prio5.31 versus2.81native; normal typed-read guard and NULL branch remain',compiler_shape='preserve bounds/type/lifetime; no unchecked pointer or guard deletion',scope='current137 five-body timing',limit='guard and ordinary code costs not isolated'),
 dict(priority='5',contributor='register spills',current_member='double_rq_lock',evidence='frames.csv;path-summary.csv',measured_effect='same queue9.69 to9.06ns; distinct14.22 to14.38ns;24-byte frame to0',compiler_shape='resolve parallel pointer selections into PHIs before calls',scope='current137; three resident copies',limit='spill removal does not give a universal speed win'),
 dict(priority='unresolved',contributor='native calls already in source',current_member='nine roots with17 sites',evidence='inventory.csv;path-summary.csv',measured_effect='new uncontended lock bodies within about0.3-1.3ns of native; source lock work remains',compiler_shape='binding already direct; retain the actual source calls and atomic effects',scope='four current lock paths plus earlier completion samples',limit='not all native-call roots timed; no isolated boundary price'),
 dict(priority='unresolved',contributor='external saved loop state',current_member='none in five new bodies',evidence='ir.csv;WK-selection.csv',measured_effect='not measured by this fixture',compiler_shape='earlier priority grouping is separate evidence; cpupri_find absent from current137',scope='current membership restriction',limit='do not import excluded old callback costs into current ranking')]
r.write('contributors.csv',rows)
ident=[]
for path in [ROOT/'.build/rt-scheduler-frontier-20261015-07/coherent-substrate-image/vmlinux',ROOT/'.build/rt-scheduler-frontier-20261015-07/coherent-substrate-image/vmlinux.o',ROOT/'.build/rt-scheduler-frontier-20261015-07/libbpf/libbpf.a',table,HERE/'controls.cpp']:
 data=path.read_bytes();ident.append(dict(path=str(path.relative_to(ROOT)),bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
r.write('source-identities.csv',ident)
latest=ROOT/'docs/history/wk-runs/wk-sched-compiler-refresh-20261015T225224Z/functions-01.csv'
new={x['function']:x for x in csv.DictReader(latest.open())};old={x['function']:x for x in csv.DictReader(table.open())};scope=list(csv.DictReader((HERE/'coverage.csv').open()));readback=[]
for x in scope:
 n=x['function'];y=new[n];readback.append(dict(function=n,timed_here=x['timed_here'],RT_active=x['RT_active'],WK_215253Z_admitted=old[n]['own_body_admitted'],WK_225224Z_admitted=y['own_body_admitted'],latest_verdict=y['own_body_verdict'],latest_cause=y['cause'],latest_load_instruction=y['load_instruction'],latest_owner=y['owner']))
r.write('latest-WK-readback.csv',readback);assert sum(x['WK_225224Z_admitted']=='True' for x in readback)==131
assert sum(x['historically_timed']=='1' and new[x['function']]['own_body_admitted']=='True' for x in scope)==109
for path in HERE.glob('*.py'):compile(path.read_text(),str(path),'exec')
for path in HERE.glob('*.csv'):
 assert path.stat().st_size<=1000000
 with path.open() as f:
  rows=list(csv.reader(f));assert rows and all(len(x)==len(rows[0]) for x in rows),path
print('234 WK admissions;137 linked;112 historically timed;5 new;25 untimed. CSV/schema/source checks pass.')
