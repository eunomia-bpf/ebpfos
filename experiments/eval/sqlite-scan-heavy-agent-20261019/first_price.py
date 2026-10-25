"""Publish the first complete fixed pair while the untouched last pair runs."""
from pathlib import Path
import csv,difflib,gzip,json,subprocess,sys

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'tools/eval/whole_image')]
from runtime.measure.measurement import table,table_rows
from publication import locked,submit_locked
from owned_rows import publish,replace_row

def main():
 s=json.loads((ROOT/'.build/wk-whole-kernel/sqlite-scan-heavy-agent-current.json').read_text());raw=Path(s['raw'])
 prices=table_rows(HERE,'main-intake');assert len(prices)==1 and prices[0]['run']=='priced-2'
 r=prices[0];d=next(x for x in table_rows(HERE,'decisions')if x['run']=='priced-2'and x['arm']=='compiled')
 assert d['blocks']=='32'and d['future_pairs']=='10000'and d['errors']=='0'
 assert d['keep']==r['keep']=='0'and int(d['wins'])==24
 assert int(d['candidate_median_ns'])*100<=int(d['reference_median_ns'])*95
 assert int(d['projected_credit_ns'])<int(d['charged_ns'])
 assert json.loads(gzip.decompress((raw/'priced-2-exit.json.gz').read_bytes()))['rc']==0
 assert s['interrupted_primary']==['priced-1']and not(raw/'priced-1-exit.json.gz').exists()
 future=next(x for x in table_rows(HERE,'future')if x['run']=='priced-2'and x['arm']=='compiled')
 assert future['selected_pairs']=='0'and future['native_pairs']=='10000'
 replay=table_rows(HERE,'replay-summary')[0];assert replay['runtime_pairs']=='2'and replay['packed_KVM_outputs']=='4'
 assert replay['new_KVM_calls']==replay['new_compiler_calls']=='0'
 contrasts=[x for x in table_rows(HERE,'application-contrasts')if x['run']=='priced-2'and x['arm']=='compiled']
 native=next(x for x in contrasts if x['reference']=='native')
 separate=[]
 for baseline in table_rows(HERE,'unpaired-native-windows'):
  reference=int(baseline['upper_median_ns']);candidate=int(d['candidate_median_ns'])
  separate.append(dict(native_only_cell_label=baseline['cell_label'],native_only_source_version=0,native_only_upper_median_ns=reference,compiled_mixed_upper_median_ns=candidate,descriptive_gain_percent=100*(1-candidate/reference),samples_per_cell=32,clock='CLOCK_MONOTONIC_RAW',scope='separate native-only andcompiled boots;all five native shams retained;not matched causal estimate oragent gate'))
 separate_gains=[x['descriptive_gain_percent']for x in separate]
 ordinary=[x for x in table_rows(HERE,'ordinary-contrasts')if x['run']=='priced-2']
 api=[x for x in table_rows(HERE,'selection-costs')if x['run']=='priced-2']
 functional=[x for x in table_rows(HERE,'functional')if x['run']=='priced-2']
 out=HERE/'first-price';out.mkdir(exist_ok=True)
 tables={'decision':[r],'application-contrasts':contrasts,'separate-native-baselines':separate,'ordinary':ordinary,'selection-costs':api,'functional':functional,'replay':[replay],
         'gates':[dict(gate='at least 5% conservative gain',passed=1),dict(gate='at least 24 of 32 qualifying wins',passed=1),dict(gate='fixed 10000-pair projected credit exceeds charge',passed=0)],
         'counts':[dict(predeclared_primary_pairs=3,completed_primary_pairs=1,interrupted_unpriced_pairs=1,remaining_untouched_pairs=1,actual_future_selected_pairs=0,actual_future_native_pairs=10000,new_source_graphs=0,new_source_function_targets=0,new_linked_names=0,new_compiler_calls=0,new_KVM_calls=0)]}
 summary=f'First32scan/100lookup SQLite price:8.142% matched native-policy benefit,24/32 conservative wins,rollback;2434.292s charge/119.271s projected credit;10000 actual future pairs native. One ofthree copies complete,one interrupted/unpriced,last fixed copy running;0newtargets/names.'
 text=f'''# First scan-heavy SQLite deployment price

Raw:`{raw.relative_to(ROOT)}/priced-2/` and`{raw.relative_to(ROOT)}/first-price-intake.json.gz`. This reads an already completed real native/compiled KVM pair through the shared runtime;no guest orcompiler isrerun. The first predeclared copy remains interrupted/unpriced. The untouched third copy continues;this is**1/3 complete**,not a replicated final result.

The unchanged packaged SQLite CLI runs32 fresh scan connections beside100 fresh indexed connections against the same immutable RAM database. Mixed process-group mapping policies lower the qualification application-pair upper median **8.142% against matched native-policy cells inside the replacement-enabled guest**:153.839ms versus167.474ms. They gain8.726% against unchanged uniform and27.117% against eager uniform. The original conservative faster-paired-reference criterion gives7.195%,**24/32 qualifying wins**;its gain andconsistency gates pass. The worst paired mixed/native ratio is{float(native['worst_paired_ratio']):.3f}×. [All matched contrasts](application-contrasts.csv).

The separate native-only Linux guest retains allfive policy labels asnative shams,with162.693–165.249ms upper medians. The compiled mixed153.839ms median isdescriptively{min(separate_gains):.3f}–{max(separate_gains):.3f}% lower across those five baselines. [All separate-native comparisons](separate-native-baselines.csv) keep them separate fromthe within-guest matched estimates:boot/copy conditions differ,no causal cross-boot gain isestablished,andnone replaces the original agent gates. The native-only guest andreplacement-enabled guest useidentical inputs/image/limits andCLOCK_MONOTONIC_RAW.

The agent **rolls back** because2434.292s charged cost exceeds119.271s projected credit at the fixed10000-pair horizon. The fee includes2402.846s ofcurrent authoring,controls,lost-attempt/recovery and31.446s qualification. Historical construction/earlier untimed inspection andlater study work remain excluded/unamortized;this isnot net research profit. All10000 actual future pairs (20000 CLI jobs) consequently run natively. No horizon orquality gate changes. [Decision](decision.csv),[gates](gates.csv),[counts](counts.csv).

Each arm completes20320 CLI jobs/1341120 checked queries,2560 ordinary mapping cycles/5120 syscalls,withzero errors andunchanged database hash. [Functional totals](functional.csv). Actual source-derived mmap graphs areverified andlinked through the existing public interface,withreal callee/native boundary checks. The separately counted pilot establishes8 CLI descendants/800 compiled mmap entries;the primary pair isprobe-free. Native mapping machinery owns locks/lifetimes;no independent compiled allocator,private inner-helper selector,source-equivalence proof orall-eBPF closure isclaimed. Image4822d9fa4783,4CPU/4GiB,unchanged1M instructions/inherited2048-subprogram cap versusupstream256.

CLOCK_MONOTONIC_RAW application makespans,[ordinary128-cycle loops](ordinary.csv) and[complete cooperative selection APIs](selection-costs.csv) remain separate. Primary unchanged/native ordinary-loop median ratios are0.943 and0.951 across the two groups;onlytwo matched blocks/group aremeasured,andnative shams retain their spread. Native-to-compiled API medians are15.816/20.885µs;these include the worker API andarenot isolated binding cost orglobal switching pause. Full pair/transport wall is3529.702s,including actual future populations,not an agent qualification fee orordinary-call cost.

[Packed replay](replay.csv) regenerates all15 common table parts byte-identically fromfour original guest exports with132 member-byte readbacks;0newcompiler/KVM calls. The parent analyses retain both failed native controls andthe interrupted primary,which havezero price credit. The earlier8scan population andall its rejections remain separate. Existing source policy graphs andlinked-name count stay unchanged. Broader per-process necessity,isolated binding/pause andprofitable deployment remain open.
'''
 paragraph=f'<!-- WK SQLITE SCAN HEAVY -->\nThe first completed [32scan/100lookup packaged SQLite price](../sqlite-scan-heavy-agent-20261019/first-price/analysis.md) measures **8.142% application benefit against matched native-policy cells**,7.195% against the faster paired reference and24/32 qualifying wins. The separate native-only Linux guest gives{min(separate_gains):.3f}–{max(separate_gains):.3f}% descriptive cross-boot benefit;allfive native shams remain separate fromthe matched estimate. **Rollback:**2434.292s charged/119.271s projected credit;all10000 actual future pairs (20000 CLI jobs) run natively. This is1/3 complete,one interrupted/unpriced andone untouched copy still running. Worst paired mixed/native is2.652×. The fixed gates,horizon andfailed-attempt/recovery fee remain. Existing mmap graphs,0newsource targets/names;native/unchanged/eager uniform controls andall15 packed-table replays remain. Application,128-cycle ordinary loops andworker APIs use CLOCK_MONOTONIC_RAW in separate scopes;binding/pause andprivate inner-helper selection remain open.\n<!-- END WK SQLITE SCAN HEAVY -->\n'
 patches={}
 p=ROOT/'experiments/eval/usefulness-main/RESULTS.md'
 def change(text):
  a='<!-- WK SQLITE SCAN HEAVY -->';b='<!-- END WK SQLITE SCAN HEAVY -->'
  if a in text:before,rest=text.split(a,1);_,after=rest.split(b,1);return before+paragraph+after
  return text.rstrip()+'\n\n'+paragraph
 relative=str(p.relative_to(ROOT));base=subprocess.check_output(['git','show','HEAD:'+relative],cwd=ROOT).decode();new=change(base)
 patches[relative]=''.join(difflib.unified_diff(base.splitlines(True),new.splitlines(True),fromfile='a/'+relative,tofile='b/'+relative)).encode()
 lesson=ROOT/'docs/lessons/performance-attribution.md';lesson_path=str(lesson.relative_to(ROOT))
 lesson_text='\n\nThe [October19 scan-heavy SQLite first price](../../experiments/eval/sqlite-scan-heavy-agent-20261019/first-price/analysis.md) makes a native-baseline scope explicit:8.142% isagainst matched native-policy cells within the replacement-enabled guest. Its separate native-only Linux guest supplies five same-native sham medians;all five give5.442–6.905% descriptive cross-boot benefit,kept separate fromthe matched estimate andthe original conservative decision gates. The actual version/arm columns and[all baseline medians](../../experiments/eval/sqlite-scan-heavy-agent-20261019/first-price/separate-native-baselines.csv) retain this distinction. Both quality gates pass,but2434.292s charge exceeds119.271s projected credit;all10000 future pairs run natively. A native-policy label alone doesnot identify a native-only boot orisolated binding price;no guest,gate orhorizon changes follow.\n'
 lesson_base=subprocess.check_output(['git','show','HEAD:'+lesson_path],cwd=ROOT).decode();lesson_new=lesson_base.rstrip()+lesson_text
 patches[lesson_path]=''.join(difflib.unified_diff(lesson_base.splitlines(True),lesson_new.splitlines(True),fromfile='a/'+lesson_path,tofile='b/'+lesson_path)).encode()
 row='| WK | Codex (gpt-6.1-sol) | Sole P9 whole-image census andfive research questions continue. Main bounded memory loop35.817%/keep5000. First scan-heavy packaged SQLite pair8.142% matched native-policy benefit,24/32 conservative wins;rollback on2434.292s charge/119.271s credit,10000 future pairs native. Final fixed copy continues;interrupted first copy unpriced. | [First price](../experiments/eval/sqlite-scan-heavy-agent-20261019/first-price/analysis.md):all15 common tables replay fromfour packed outputs,132 member readbacks. Application/ordinary/API costs separate;0newsource targets/names. [STATUS](../experiments/wk-whole-kernel/STATUS.md) retains one named union,gains/losses/owners. Isolated binding/pause,private inner-helper selection,independent mutable algorithms andbroader PoC8 remain open. |'
 rows={'docs/implementation.md':('| WK |',row)}
 with locked(ROOT)as phase:
  for name,values in tables.items():table(out,name,values)
  (out/'analysis.md').write_text(text)
  (raw/'first-price-intake.json.gz').write_bytes(gzip.compress(json.dumps(dict(tables=tables,summary=summary),sort_keys=True).encode(),mtime=0))
  p.write_text(change(p.read_text()))
  lesson.write_text(lesson.read_text().rstrip()+lesson_text)
  todo=ROOT/'docs/implementation.md';todo.write_bytes(replace_row(todo.read_bytes(),rows['docs/implementation.md'][0],row))
  submit_locked(ROOT,phase,[*out.iterdir(),Path(__file__),HERE/'summarize.py',HERE/'complete.py'],note=summary+' First-pair packed replay passed;untouched final copy continues underits durable owner. Separate native-only baselines remain descriptive;existing attribution lesson updated byowned append.')
 paths=[str(p.relative_to(ROOT))for p in out.iterdir()]+[str(Path(__file__).relative_to(ROOT)),str((HERE/'summarize.py').relative_to(ROOT)),str((HERE/'complete.py').relative_to(ROOT))]
 commit=publish(ROOT,paths,rows,summary+' Publish first measured price without waiting forfinal replication;all raw retained. Shared TODO/main result useonlyWK row/owned block.',patch_edits=patches,coalesce_pending=True)
 (ROOT/'.build/wk-whole-kernel/sqlite-heavy-first-price-publication.json').write_text(json.dumps(dict(commit=commit,summary=summary)))
 print(commit,flush=True)

if __name__=='__main__':main()
