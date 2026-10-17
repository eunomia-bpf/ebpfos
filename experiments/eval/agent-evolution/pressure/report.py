#!/usr/bin/env python3
"""Read actual selected/control pressure windows and resource decisions."""
from pathlib import Path
import argparse,csv,gzip,io,json

ROOT=Path(__file__).resolve().parents[4]
def rows(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def write(path,data):
 with path.open('w',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for r in data for k in r)),lineterminator='\n');writer.writeheader();writer.writerows(data)
 assert path.stat().st_size<=1000000

def extract(raw,out):
 plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));all_rows={k:[] for k in ['pressure','decision','limits','checks','entry-bytes','loads']};attempts=[]
 for arm in plan['arms']:
  folder=raw/arm;rc=int(gzip.decompress((folder/'controller.rc.gz').read_bytes()));assert rc==0,(arm,rc)
  summary=json.loads(gzip.decompress((folder/'summary.json.gz').read_bytes()));assert summary['errors']==0 and summary['held_processes']==2
  for name,destination in all_rows.items():destination.extend(dict(arm=arm,**r) for r in rows(folder/(name+'.csv.gz')))
  for name in ['clock-before','clock-after']:assert gzip.decompress((folder/(name+'.gz')).read_bytes()).strip()==b'tsc'
  attempts.append(dict(arm=arm,controller_rc=rc,clock_before='tsc',clock_after='tsc'))
 samples=all_rows['pressure'];decisions=all_rows['decision'];checks=all_rows['checks'];entries=all_rows['entry-bytes'];loads=all_rows['loads'];limits=all_rows['limits']
 assert checks and all(r['passed']=='1' for r in checks)
 assert all(r['matched']=='1' for r in entries)
 assert len(samples)==len(plan['arms'])*len(plan['cases'])*len(plan['phases'])*2
 summary_rows=[]
 for arm in plan['arms']:
  measured=[r for r in samples if r['arm']==arm];pids={r['pid'] for r in measured};assert len(pids)==2 and '1' in pids
  for spec in plan['cases']:
   name=spec['name'];case=[r for r in measured if r['case']==name]
   for pid in pids:
    sequence=[r for r in case if r['pid']==pid];assert [r['phase'] for r in sequence]==plan['phases']
    for row in sequence:
     row['process']='selected' if pid=='1' else 'control'
     assert int(row['regions'])==spec['regions'] and row['first_errno']==row['data_errors']=='0'
     assert int(row['completed_pairs'])==(spec['regions'] if row['phase'] in ['B','P','D','R'] else 0)
     if row['phase']=='F':assert row['vmas_after']=='0'
   selected={r['phase']:r for r in case if r['pid']=='1'};control={r['phase']:r for r in case if r['pid']!='1'}
   baseline=int(selected['B']['vmas_after']);proposed=int(selected['P']['vmas_after']);extra=proposed-baseline
   assert all(int(control[p]['vmas_after'])==int(control['B']['vmas_after']) for p in ['P','D','R'])
   assert int(selected['R']['vmas_after'])==baseline
   decision=next(r for r in decisions if r['arm']==arm and r['case']==name)
   expected_keep=arm!='native' and extra<=plan['maximum_extra_region_vmas']
   assert int(decision['keep'])==int(expected_keep) and int(decision['extra_region_vmas'])==extra
   assert int(decision['complete_pairs'])==spec['regions'] and decision['first_errno']=='0'
   version=0 if arm=='native' else 2 if expected_keep else 1
   assert int(decision['version'])==int(selected['D']['version'])==version
   if not expected_keep:assert int(selected['D']['vmas_after'])==baseline
   limit=next(r for r in limits if r['arm']==arm and r['case']==name)
   assert int(limit['requested_limit'])==int(limit['readback_limit'])==max(int(limit['selected_initial_maps']),int(limit['control_initial_maps']))+spec['headroom']
   assert all(int(r['map_limit'])==int(limit['requested_limit']) for r in case if r['phase'] in ['B','P','D','R'])
   assert all(int(r['map_limit'])==int(limit['original_limit']) for r in case if r['phase']=='F')
   summary_rows.append(dict(arm=arm,case=name,regions=spec['regions'],selected_initial_maps=limit['selected_initial_maps'],control_initial_maps=limit['control_initial_maps'],mapping_limit=limit['requested_limit'],selected_original_region_vmas=baseline,selected_proposed_region_vmas=proposed,selected_extra_region_vmas=extra,selected_decision_region_vmas=selected['D']['vmas_after'],selected_repaired_region_vmas=selected['R']['vmas_after'],selected_completed_proposed_pairs=selected['P']['completed_pairs'],control_completed_proposed_pairs=control['P']['completed_pairs'],keep=decision['keep']))
  if arm=='native':assert not [r for r in loads+entries if r['arm']==arm]
  else:
   assert all(int(r['rc'])==(-13 if r['body']=='faulty' else 0) for r in loads if r['arm']==arm)
   assert [r for r in entries if r['arm']==arm][-1]['phase']=='restore'
 counts=dict(kvm_boots=len(attempts),concurrent_processes=2,selected_processes=1,cases=len(plan['cases']),samples=len(samples),completed_protection_pairs=sum(int(r['completed_pairs']) for r in samples),sentinel_comparisons=3*sum(int(r['regions']) for r in samples),check_rows=len(checks),failed_checks=0,matching_entry_byte_checks=len(entries),faulty_body_refusals=sum(r['body']=='faulty' and int(r['rc'])==-13 for r in loads),compiled_keeps=sum(r['keep']=='1' for r in decisions if r['arm']!='native'),compiled_resource_rollbacks=sum(r['keep']=='0' for r in decisions if r['arm']!='native'),new_whole_image_linked_credit=0,per_call_cost_isolated=False)
 out.mkdir(parents=True,exist_ok=True)
 for name,data in [('samples',samples),('decisions',decisions),('limits',limits),('checks',checks),('entries',entries),('loads',loads),('attempts',attempts),('cases',summary_rows),('counts',[dict(metric=k,value=v) for k,v in counts.items()])]:write(out/(name+'.csv'),data)
 table=[]
 for row in summary_rows:
  if row['arm']=='native':continue
  table.append('| '+ ' | '.join(str(row[k]) for k in ['case','regions','selected_initial_maps','mapping_limit','selected_original_region_vmas','selected_proposed_region_vmas'])+' | '+('keep' if row['keep']=='1' else 'rollback')+' |')
 text=f'''# Availability and resource decisions in the held-process agent loop

Two real KVM boots test the [same source-derived proposal](../proposal.json) and no-hook native entry used by the initial agent loop: one separate native oracle, then one verified compiled boot. Both hold PID1 and one control process until code and the guest's mapping limit are restored. This measures application availability and retained-state repair, not timing benefit or isolated call cost. No new whole-image replacement credit is added.

Each case creates faulted three-page regions separated by guards, then retains the same mappings through original B, proposal P, decision D and original-repair R windows. Both processes execute ordinary `mprotect` pairs. Before B, only the guest's Linux `vm.max_map_count` becomes the larger initial process map count plus the declared headroom; this changes no verifier limit. The agent's pressure objective is all pairs successful, unchanged content and zero additional region VMAs. This deliberately stricter resource objective is separate from the earlier four-VMA timing objective.

| Compiled case | Regions | Initial total maps | Mapping limit | Original region VMAs | Proposal region VMAs | Decision |
|---|---:|---:|---:|---:|---:|---|
'''+ '\n'.join(table)+f'''

All {counts['completed_protection_pairs']:,} protection pairs complete with no syscall error; all {counts['sentinel_comparisons']:,} sentinel comparisons and {counts['check_rows']} checks pass. The unselected process keeps original VMA behavior in every proposal/decision window. The compiled boot makes {counts['compiled_keeps']} bounded keep decisions and {counts['compiled_resource_rollbacks']} resource rollback decisions; D observes the actually selected version. Ordinary calls on the same retained mappings under original code restore each region's baseline VMA count, then every arena unmaps. Code restoration alone is not claimed to invert completed memory state. All {counts['matching_entry_byte_checks']} entry-byte checks match; the faulty body refuses at -13 before publication. [Cases](cases.csv), [every window](samples.csv), [decisions](decisions.csv), [limits](limits.csv), [checks](checks.csv), [entries](entries.csv).

The earlier [unbounded-policy ENOMEM counterexample](../../usefulness/resource-analysis.md) remains valid for that different proposal. Here the retained complete-C candidate guards deferral by total map count below128 and more than16 maps of headroom. The native and compiled observations test this bounded proposal at low headroom and at512 regions; they are not a causal compiler delta against the older policy or a universal availability proof. Shared-state interleavings, arbitrary task/object routing and general per-call cost remain open. No function is newly declared verified from host simulation, and no verifier/JIT/kernel change or new KOperation is introduced.

Raw: `{raw.relative_to(ROOT)}/`; compressed declared plan, exact actual source/tools/derived inputs, compilation logs, QEMU commands, serial exports, load/verifier logs and JIT/journal evidence. The two real body objects, field metadata and native sites are byte-identical to the initial agent run; preparation replaces only this userspace controller. Borrowed image9fee8d4a292c, Linux7.1.8#6, four CPUs/2GiB, actual before/after TSC, unchanged million-instruction budget and inherited2048-versus-upstream256 subprogram cap. No canonical IR/BTF/image copy. Restore `prepared-inputs.tar.gz` into owned scratch and point a state JSON's `build` there and `raw` at a fresh results directory; use `run.py --state STATE --label LABEL` with or without `--native`. Reproduce extracts using `report.py --raw {raw.relative_to(ROOT)} --out OUT`. Coverage refreshes remain twice daily and the single full-image census continues independently.
'''
 retired=raw/'retirement.json.gz'
 if retired.exists():
  r=json.loads(gzip.decompress(retired.read_bytes()))['retirement'];write(out/'retirement.csv',[r]);text+=f"\nAfter analysis/CSVs were pushed, {r['archived_members_byte_compared']} archived members were byte-compared before retiring `{r['path']}`: {r['regular_files']} regular files /{r['allocated_file_bytes']} allocated file bytes. [Retirement](retirement.csv). All CSVs and this analysis reproduce after deletion. Compressed evidence and borrowed images remain; allocated file bytes are not exclusive disk reclamation.\n"
 (out/'analysis.md').write_text(text);return counts

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve())))
if __name__=='__main__':main()
