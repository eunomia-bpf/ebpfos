#!/usr/bin/env python3
"""Replay unchanged application checks and independently sum actual loop costs."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,math,statistics
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('crypto_base',HERE.parent/'crypto-agent-loop/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
def unpack(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--out',type=Path,default=HERE);p.add_argument('--partial',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 result=base.report(a.raw,a.out,a.partial,decision_cost_key='charged_cost_ns');client=base.client_evidence(a.raw,a.out);base.additional_evidence(a.raw,a.out)
 setup=unpack(a.raw/'setup.json.gz');assert setup['clock']=='CLOCK_MONOTONIC_RAW'and setup['end_raw_ns']-setup['begin_raw_ns']==setup['elapsed_ns']>0
 budgets=[];decisions=[]
 for path in sorted((a.raw/'kvm').iterdir()):
  if not path.is_dir()or not(path/'controller.rc.gz').exists():continue
  label=path.name;target,arm=label.split('-',1);budget=unpack(a.raw/(label+'-budget.json.gz'));attempt=unpack(a.raw/(label+'-attempt.json.gz'));assert budget['clock']==attempt['clock']=='CLOCK_MONOTONIC_RAW'
  expected_setup=expected_preflight=0
  if arm in ['forward','reverse']:
   expected_setup=setup['elapsed_ns']//4;preflight=unpack(a.raw/(target+'-counted-attempt.json.gz'));assert preflight['clock']=='CLOCK_MONOTONIC_RAW';expected_preflight=preflight['host_guest_wall_ns']//2
  assert budget['setup_share_ns']==expected_setup and budget['preflight_share_ns']==expected_preflight and budget['known_cost_ns']==expected_setup+expected_preflight
  d=base.read(path/'decision.csv.gz')[0];summary=base.read(path/'summary.csv.gz')[0];q=int(d['qualification_ns']);elapsed=int(d['predecision_guest_ns']);known=int(d['known_cost_ns']);charged=int(d['charged_cost_ns']);assert 0<q<=elapsed<int(summary['round_ns']);assert known==budget['known_cost_ns']and charged==known+elapsed
  legacy=arm in ['forward','reverse']and int(d['wins'])*4>=int(d['samples'])*3 and float(d['median_gain'])>=.05 and float(d['projected_credit_ns'])>q
  assert int(d['guest_only_keep'])==legacy
  budgets.append(budget)
  if arm not in ['forward','reverse']:continue
  assert attempt['controller_rc']==0
  decisions.append(dict(arm=label,target=target,fixed_future_jobs=int(d['future_jobs']),paired_wins=int(d['wins']),samples=int(d['samples']),median_gain=float(d['median_gain']),projected_credit_ns=float(d['projected_credit_ns']),cold_guest_qualification_ns=q,shared_host_setup_ns=expected_setup,shared_counted_preflight_ns=expected_preflight,all_predecision_guest_ns=elapsed,post_load_profile_and_switch_ns=elapsed-q,charged_known_cost_ns=charged,qualification_only_shadow_keep=legacy,actual_cost_aware_keep=d['keep']=='1',actual_future_version=2 if d['keep']=='1'else 0,host_guest_launch_to_completion_ns=attempt['host_guest_wall_ns'],scope='known measured-loop cost lower bound; historical candidate/client/image build and current boot/transport excluded from decision; global only'))
 base.write(a.out,'known-costs',budgets);base.write(a.out,'cost-decisions',decisions)
 samples=list(csv.DictReader((a.out/'application-summary.csv').open()));floors=[]
 for r in samples:
  if not r['arm'].endswith(('forward','reverse'))or int(r['version'])not in [1,2]:continue
  native=next(x for x in samples if x['arm']==r['target']+'-native'and x['phase']==r['phase'])
  floors.append(dict(arm=r['arm'],target=r['target'],version=r['version'],phase=r['phase'],job_median_ns=r['median_ns'],separate_native_same_phase_median_ns=native['median_ns'],ratio=float(r['median_ns'])/float(native['median_ns']),scope='same inputs/image/clock; independent guests and loaded residency differ; not a causal binding price'))
 base.write(a.out,'application-native-floor',floors)
 accounting=[dict(metric='measured_shared_setup_ns',value=setup['elapsed_ns'],scope=setup['scope'])]
 if len(decisions)==4:
  preflight=sum(unpack(a.raw/(t+'-counted-attempt.json.gz'))['host_guest_wall_ns']for t in ['unlocked','locked']);allocated=sum(r['shared_host_setup_ns']+r['shared_counted_preflight_ns']for r in decisions);assert 0<=setup['elapsed_ns']+preflight-allocated<=5
  accounting.extend([dict(metric='two_counted_preflight_host_walls_ns',value=preflight,scope='observed complete host guest intervals'),dict(metric='allocated_known_setup_and_preflight_ns',value=allocated,scope='setup/4 per decision plus same-stratum preflight/2; integer truncation at most5ns total'),dict(metric='cost_rejections_after_qualification_only_shadow_keep',value=sum(r['qualification_only_shadow_keep']and not r['actual_cost_aware_keep']for r in decisions),scope='shadow uses new trial data; no extra executed legacy treatment'),dict(metric='actual_priced_future_jobs',value=sum(r['fixed_future_jobs']for r in decisions),scope='actual decision-controlled jobs,not an extrapolated horizon')])
 base.write(a.out,'loop-cost-accounting',accounting)
 if not a.partial:
  assert result['successful_KVM_boots']==8 and result['application_jobs']==984 and result['priced_decisions']==4 and len(decisions)==4
  base.write(a.out,'research-questions',[dict(question=q,result=r,limitation=l)for q,r,l in [('coverage','12 root instances; 0 new linked or witnessed names','all-eBPF closure unmeasured'),('overhead','unchanged whole-job and mprotect-pair controls retain both orders','not isolated ordinary helper-call or binding cost'),('switching','actual native/compiled targets checked; restore/release in all6 nonnative guests','API/journal walls are not isolated pause; global inner function'),('safety',str(client['jobs'])+' checked real-library jobs with state/COW/access/authentication/cleanup checks','bounded clients; explicit unlock not security-equivalent; no general shared-mm/state rollback proof'),('usefulness',str(result['kept'])+' keeps; '+str(result['rejected'])+' cost-aware rejections on fixed100-job horizon','measured-loop lower bound; not an intrinsic minimal deployment-cost bound or full historical payback')]])
 print(json.dumps(dict(result=result,client=client,cost_decisions=decisions)),flush=True)
if __name__=='__main__':main()
