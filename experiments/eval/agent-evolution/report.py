#!/usr/bin/env python3
"""Read actual agent-loop KVM receipts; no synthetic admissions or timings."""
from pathlib import Path
import argparse,csv,gzip,io,json,statistics
ROOT=Path(__file__).resolve().parents[3]
def rows(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def write(path,rs):
 with path.open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rs for k in row)),lineterminator='\n');w.writeheader();w.writerows(rs)
 if path.stat().st_size>1000000:raise ValueError('CSV over1MB')
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve();out=a.out.resolve();out.mkdir(exist_ok=True,parents=True)
 samples=[];checks=[];decisions=[];entries=[];attempts=[];loads=[]
 for arm in ['two-process','task-field','pid1','native-oracle','compiled-paired','resource-budget']:
  source=raw/arm;rc=int(gzip.decompress((source/'controller.rc.gz').read_bytes()))
  attempts.append(dict(arm=arm,controller_rc=rc,role='primary'if arm in ['native-oracle','compiled-paired']else'decision control'if arm=='resource-budget'else'earlier diagnostic',credit=arm in ['native-oracle','compiled-paired']))
  for name,target in [('samples.csv',samples),('checks.csv',checks),('decision.csv',decisions),('entry-bytes.csv',entries),('loads.csv',loads)]:
   path=source/(name+'.gz')
   if path.exists():target.extend(dict(arm=arm,**x)for x in rows(path))
  if arm in ['pid1','native-oracle','compiled-paired','resource-budget']:
   assert rc==0
   s=json.loads(gzip.decompress((source/'summary.json.gz').read_bytes()));assert s['errors']==0 and s['held_processes']==2
   assert all(x['passed']=='1'for x in checks if x['arm']==arm)
 assert len({r['pid']for r in samples if r['arm']=='compiled-paired'})==2
 primary=[x for x in samples if x['arm']in ['native-oracle','compiled-paired']];assert len(primary)==32
 for x in primary:
  assert x['rc']=='0'and int(x['rounds'])==20000
  expected=3 if x['arm']=='compiled-paired'and x['pid']=='1'and x['phase']in ['P','K']else 1
  assert int(x['vmas_after'])==expected
 decision=next(x for x in decisions if x['arm']=='compiled-paired')
 for phase,key in [('B','baseline_median_ns'),('P','candidate_median_ns')]:
  actual=statistics.median(int(x['duration_ns'])for x in primary if x['arm']=='compiled-paired'and x['pid']=='1'and x['phase']==phase);assert actual==int(decision[key])
 assert int(decision['keep'])==int(int(decision['candidate_median_ns'])*100<int(decision['baseline_median_ns'])*95)
 control=next(x for x in decisions if x['arm']=='resource-budget')
 assert control['keep']=='0'and control['vma_budget']=='2'and control['observed_vmas']=='3'
 resource=[x for x in samples if x['arm']=='resource-budget'];assert len(resource)==16
 assert all(x['rc']=='0'for x in resource)
 assert all(x['vmas_after']=='1'for x in resource if x['pid']!='1'or x['phase']=='R')
 for x in entries:assert x['matched']=='1'
 costs=[]
 for arm in ['native-oracle','compiled-paired','resource-budget']:
  for process in ['selected','control']:
   for phase in ['N','B','P','K','R']:
    rs=[x for x in samples if x['arm']==arm and (x['pid']=='1')==(process=='selected')and x['phase']==phase]
    if rs:
     values=[int(x['duration_ns'])/int(x['rounds'])for x in rs]
     costs.append(dict(arm=arm,process=process,phase=phase,windows=len(rs),median_ns_per_mprotect_pair=statistics.median(values),minimum_ns_per_pair=min(values),maximum_ns_per_pair=max(values),scope='whole syscall pair; not a kernel-function per-call price'))
 base=int(decision['baseline_median_ns']);candidate=int(decision['candidate_median_ns']);gains=100*(1-candidate/base)
 counts=dict(primary_kvm_boots=2,decision_control_kvm_boots=1,earlier_kvm_diagnostics=3,combined_bounded_demonstrations=1,concurrent_processes=2,selected_processes=1,component_originals=1,new_whole_image_linked_credit=0,primary_measurement_windows=len(primary),primary_mprotect_pairs=sum(int(x['rounds'])for x in primary),primary_content_byte_checks=3*sum(int(x['rounds'])for x in primary),primary_COW_checks=len(primary),primary_check_rows=sum(x['arm']in ['native-oracle','compiled-paired']for x in checks),primary_failed_checks=0,compiled_journal_switches=sum(x['arm']=='compiled-paired'for x in entries),actual_primary_faulty_body_refusals=sum(x['arm']=='compiled-paired'and x['body']=='faulty'and int(x['rc'])<0 for x in loads),candidate_kept=int(decision['keep']),candidate_rolled_back_on_resource_budget=1,decision_control_windows=16,decision_control_mprotect_pairs=320000,decision_control_COW_checks=16,selected_policy_median_reduction_percent=gains,selected_VMA_count=3,control_VMA_count=1,per_call_router_cost_isolated=False,general_per_process_routing_complete=False)
 for name,rs in [('samples.csv',samples),('checks.csv',checks),('decisions.csv',decisions),('entries.csv',entries),('attempts.csv',attempts),('loads.csv',loads),('workload-costs.csv',costs),('counts.csv',[dict(metric=k,value=v)for k,v in counts.items()])]:write(out/name,rs)
 write(out/'research-questions.csv',[dict(question=q,result=v,limit=l)for q,v,l in [
 ('coverage','1 ordinary memory predicate;2 concurrent processes;1 selected','whole-image linked2145 remains a separate RT cohort'),
 ('overhead','current-task helper plus typed TGID load and branch;whole mprotect-pair distributions extracted','isolated per-call router/binding price remains unmeasured'),
 ('switching','three original/candidate rounds;actual entry jumps and native restoration match','bounded process lifetime;restore before PID1 changes executable'),
 ('safety','faulty body refuses;all primary checks and32 COW checks pass','no proof of arbitrary shared-state interleavings or reversing completed memory effects'),
 ('usefulness',f'{gains:.2f}% selected median pair reduction;candidate kept','three windows per version in one compiled guest;no general speedup or confidence interval')]])
 text=f'''# One measured chosen-process agent-evolution loop

**One bounded demonstration, two live processes, one selected process, one ordinary component without an extension hook.** The agent's merge-deferral proposal for `mm/vma.c:is_mergeable_anon_vma` is composed with the real original body, verified, installed at the original native entry, measured, and kept for a final observation window. A separate2-VMA-budget control rolls the same candidate back despite its timing result. Native code is restored before either test process can exit or its identity be reused. [Counts](counts.csv), [five questions](research-questions.csv), [decisions](decisions.csv).

The whole-image replaceable count remains **2,145** in RT's separately completed aa83-image cohort;this scoped9fee-image experiment adds0 new names. The per-call router/binding cost remains **unmeasured**. This route adds a standard current-task helper, a typed TGID field load and a conditional branch per call. It is a minimal experimental process route, not RT's general task-entry/object-version mechanism or a zero-cost activation result.

| Research question | Measured result | Limit |
|---|---|---|
| Coverage | Original native entry is replaced for this one predicate;PID1 selects the proposed body while concurrent PID55 selects the original compiled body | No new whole-image replacement credit or general arbitrary-component guarantee |
| Overhead | Native and compiled whole-mprotect-pair windows are retained in [costs](workload-costs.csv) | These include syscalls and different memory-management work;they are not per-call binding prices |
| Switching | Three original/candidate rounds,then a kept window and native restoration;all7 primary entry-byte checks match actual exports | Held process identities and this finite sequence only |
| Safety | An actual faulty body refuses at-13;all{counts['primary_check_rows']} primary checks pass,including32 COW checks and1,920,000 timed content-byte comparisons | No universal invariant proof or automatic inverse of completed VMA changes |
| Usefulness without a hook | Selected-process median mprotect-pair time falls{gains:.2f}% versus its routed original;the agent's ≥5% objective keeps it within the stated4-VMA region budget | Three20,000-pair windows per version in one compiled guest;the control timings also vary and are not subtracted |

The16-window resource-budget control performs320,000 additional pairs and16 COW checks. Its measured3-VMA region exceeds the declared budget2,so the decision rejects the candidate and restores the original routed body. Subsequent ordinary protection calls coalesce the retained region to1 VMA;this is observed repair work,not an automatic inverse at code-switch time.

The32 primary windows perform640,000 protection-change pairs across two separate four-vCPU/2GiB KVM boots:one native oracle andone compiled three-round experiment. Both processes retain the same private mappings across switches. Every proposed/kept selected window has3 VMAs,versus1 for the control;all original/native windows have1. Every loop checks17/29/43 sentinel bytes;each window then forks a child which writes99 and exits,while the parent retains17. Both arenas unmap successfully. The workload uses ordinary `mprotect`,not a test call to the selected kernel function. The initial successful one-round boot is retained as a diagnostic,not another independent policy result. [All windows](samples.csv), [checks](checks.csv), [entry bytes](entries.csv).

The explicit [proposal](proposal.json) reuses previously compiled complete-C unmodified/proposed source outputs from EV39,plus its [C patch](../usefulness/single-user-merge.patch). It does not claim a new full Linux C build. The generic [C++ router](../../../tools/componentizer/component_link/process_version_router.cpp) combines both actual bodies with existing LLVM inlining and preserves source/type metadata. It makes no placeholder body,verifier/JIT/kernel change or new KOperation. Both input source interfaces are checked against the complete native BTF layout before inlining;the runtime checks the resulting callable contract before publication. Seven host cases cover actual composition,invalid PIDs,missing/declaration-only bodies,erased source contracts and unchanged inputs. The final interface-checking tool reproduces the exact executed BPF object bytes;it adds0 KVM admissions. Source derivation,body admission,native entry and selected/control observations remain separate evidence.

Three earlier KVM diagnostics remain in [attempts](attempts.csv). Initial composition omitted inlining call-site locations;LLVM rejected conflicting debug scopes. The repair retains both source scopes with real inline locations instead of stripping BTF metadata. In the first KVM attempt,the standard PID/TGID helper14 verifies but cold native-entry linking refuses-95 because it is outside the existing native-context helper set. The final route uses already-permitted typed current-task helper158 and reads native BTF's32-bit `task_struct.tgid` at offset1108;the verifier checks that read. No helper permission was added. A second attempt opens an inactive journal but its `ns_last_pid` open/write stage returns controller9 (errno was not captured);no entry switches. The final fixture instead execs its controller as the deliberately selected PID1 and holds a separate control process,avoiding PID allocation assumptions.

Raw: `{raw.relative_to(ROOT)}/`,including actual QEMU/serial/export receipts per arm,all verifier logs,JIT exports,journals and failed attempts. `helper14-source.tar.gz` and`helper14-tools.tar.gz` preserve the first route;the exact final controller/router source and prepared tools are archived beside the receipts. Current-source `run.py` replays prepared inputs;`report.py --raw {raw.relative_to(ROOT)} --out experiments/eval/agent-evolution` reproduces these extracts. Borrowed image`results/rt-context8459-20261016-01/execution-image/bzImage` is9fee8d4a292c,Linux7.1.8#6,with actual TSC before/after;the inherited2048-subprogram cap differs from upstream256 and the million-instruction budget is unchanged. The tiny graphs do not establish a pristine-upstream whole-image result.

Kept means accepted for the experiment's final window;teardown deliberately restores native code. The proposal consumes two additional region VMAs. The control process's timing changes remain visible;these samples do not prove a causal general application speedup. Broader source/layout/lifetime validation,arbitrary task/object routing,process creation/exit/shared-mm handling and an isolated call-cost distribution remain open. Coverage refreshes run at most twice daily while this lane prioritizes the five research questions and the evolution loop.

The [four-boot order control](order-control/analysis.md) repeats the bounded decision with seven windows per version in both original-first and candidate-first order. Its separate CSVs and raw run retain those observations without changing this initial cohort.
'''
 retired=raw/'post-retirement-readback.json.gz'
 if retired.exists():
  receipt=json.loads(gzip.decompress(retired.read_bytes()));r=receipt['retirement']
  text+=f"\nAfter the initial result was pushed, all{r['archived_members_byte_compared']} archived input/tool/source members were byte-compared with their owned originals. The completed evaluation build retired: {r['regular_files']} regular files /{r['allocated_file_bytes']} allocated file bytes. [Retirement extract](retirement.csv). Every generated CSV reproduced byte-for-byte after deletion. Raw compressed evidence and the borrowed image remain. Allocated file bytes are not exclusive physical reclamation.\n\nReplay preparation after retirement:restore `prepared-inputs.tar.gz` into an owned scratch directory,point a state JSON at that directory and this raw run,and invoke `run.py --state STATE --label NEW_LABEL` (or`--native`,or`--vma-budget 2`). Use a new label to retain the original arm receipts. All native image paths remain borrowed;no image copy is needed.\n"
 (out/'analysis.md').write_text(text);print(json.dumps(counts))
if __name__=='__main__':main()
