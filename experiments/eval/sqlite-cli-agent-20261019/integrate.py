"""Fold all three actual CLI copies into the main result and owned status lines."""
from pathlib import Path
import csv,difflib,io,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measurement import table_rows,table
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from owned_rows import replace_row,publish

def main():
 out=HERE/'measurement-readback';runs=table_rows(out,'measurement-runs');assert len(runs)==6
 decisions=[r for r in table_rows(out,'measurement-decisions')if r['arm'].startswith('priced')];assert len(decisions)==3
 pop=table_rows(out,'application-summary');scan=[r for r in pop if r['arm'].startswith('priced')and r['workload']=='sqlite-scan'];lookup=[r for r in pop if r['arm'].startswith('priced')and r['workload']=='sqlite-lookup'];ordinary=[r for r in pop if r['arm'].startswith('priced')and r['workload']=='ordinary-mmap']
 gains=[float(r['conservative_gain_percent'])for r in scan];lookup_ratios=[float(r['proposal_over_native'])for r in lookup];unchanged=[float(r['original_over_native'])for r in ordinary];policy=[float(r['proposal_over_native'])for r in ordinary]
 keeps=sum(r['keep']=='1'for r in decisions);native=5000*(3-keeps);selected=5000*keeps
 charge=[int(r['charged_cost_ns'])/1e9 for r in decisions];credit=[float(r['projected_credit_ns'])/1e9 for r in decisions]
 gain=f'{min(gains):+.3f}–{max(gains):+.3f}%';ratios=f'{min(lookup_ratios):.3f}–{max(lookup_ratios):.3f}×';price=f'{min(unchanged):.3f}–{max(unchanged):.3f}× unchanged / {min(policy):.3f}–{max(policy):.3f}× policy'
 statement=f'Packaged SQLite CLI global mmap scan gain {gain};lookup/native {ratios};{keeps}/3 keeps,actual future jobs {selected:,} selected/{native:,} native;charged {min(charge):.3f}–{max(charge):.3f}s versus {min(credit):.3f}–{max(credit):.3f}s credit. Task route remains unaccepted.'
 main=ROOT/'experiments/eval/usefulness-main';p=main/'RESULTS.md';text=p.read_text();start='<!-- PACKAGED SQLITE CLI -->';end='<!-- END PACKAGED SQLITE CLI -->'
 if start in text:text=text[:text.index(start)]+text[text.index(end)+len(end):]
 block=f'''{start}

The [fresh packaged SQLite CLI agent trial](../sqlite-cli-agent-20261019/analysis.md) adds six primary KVM boots and33,240 exact-output jobs:248,640 scan connections,108,000 indexed queries and138,240 ordinary mmap/read/munmap cycles (276,480 syscalls). All three probe-free global copies retain their prices anddecisions. **{statement}** The fixed rule requires32 matched pairs,5% median gain,24 qualifying wins andpayback over5,000 actual future scan jobs percopy. Known preparation is108.148s including refused/control source/guest walls;primary control/replica rounds are separately charged asstudy cost. These aremeasured lower bounds,not net experiment profit.

The unmodified Ubuntu SQLite3.45.1 CLI reads the same67,268,608-byte generated immutable database;each scan job opens/scans/closes eight connections. Indexed lookups are a serial global negative control,not an unselected concurrent workload. Native andunchanged-body references are required. Ordinary mapping-cycle prices are **{price} native**,including both syscalls,read,user loop andclock;API walls remain separate andbinding-only cost remains unmeasured. The first count extract mislabeled cycles as syscalls;its correction changes no raw output orratio.

This reuses the existing bounded MAP_POPULATE policy andadds0 original source targets orlinked names. Linux's checked native mapping backend andvalidation remain;all-eBPF closure/source equivalence remain unproved. On fdc2,the fresh wrapper cannot resolve its native mapping export;on aa8331,the body/global route pass butthe task manager API isabsent. Neither refusal is a policy verifier rejection. The separately frozen global plan supplies no private per-process result. Both refused routes are retained andcharged. Image aa8331 uses4CPUs/4GiB,unchanged1M instruction budget andinherited2048-subprogram cap versusupstream256. [All priced contrasts andcosts](../sqlite-cli-agent-20261019/measurement-readback/application-summary.csv),[actual decisions](../sqlite-cli-agent-20261019/measurement-readback/measurement-decisions.csv),[all future choices](../sqlite-cli-agent-20261019/measurement-readback/future.csv).

{end}
'''
 p.write_text(text.rstrip()+'\n\n'+block)
 result=main/'results.csv';existing=list(csv.DictReader(io.StringIO(result.read_text())));fields=list(existing[0]);prefix=str((out/'application-summary.csv').relative_to(ROOT));existing=[r for r in existing if r['source']!=prefix]
 for d in decisions:
  x=next(r for r in scan if r['arm']==d['arm']);r=dict.fromkeys(fields,'');r.update(component='__x64_sys_mmap',application='packaged SQLite CLI global scan '+d['arm'],proposal='reuse bounded read-only/shared MAP_POPULATE policy',gain_percent=x['conservative_gain_percent'],qualifying_wins=d['wins'],matched_samples=32,decision='keep'if d['keep']=='1'else'rollback',future_jobs=5000,charged_seconds=int(d['charged_cost_ns'])/1e9,projected_credit_seconds=float(d['projected_credit_ns'])/1e9,scope='complete controlled CLI subprocess;global scan deployment;serial indexed negative retained;108.148s preparation charged;lower bound,not netprofit;task route unaccepted;not a new target/name',source=prefix);existing.append(r)
 table(main,'results',existing,fields)
 rq=main/'research-questions.csv';data=list(csv.DictReader(io.StringIO(rq.read_text())))
 for r in data:
  if r['question']in ['usefulness without hooks','agent evolution']and 'packaged sqlite cli global mmap'not in r['answer'].lower():
   r['answer']+=';'+statement;r['limit']+=';global mmap wrapper retainsnative mapping backend;no new source target/name orprivate per-process result'
  if r['question']=='ordinary-call overhead'and '128-cycle mmap'not in r['answer']:
   r['answer']+=';128-cycle mmap/read/munmap '+price+' native';r['limit']+=';mmap cycle includes256syscalls per128cycles;not isolated binding price'
 table(main,'research-questions',data,list(data[0]))
 # Preserve every other lane's live row. The commit publisher constructs only
 # the owned line against HEAD and preserves staged/working foreign hunks.
 edits={}
 def owned(path,prefix,line):
  path=ROOT/path;before=path.read_bytes();after=replace_row(before,prefix,line)
  assert path.read_bytes()==before,'shared document moved before owned edit';path.write_bytes(after);edits[str(path.relative_to(ROOT))]=(prefix,line)
 current=next(l for l in(ROOT/'experiments/wk-whole-kernel/STATUS.md').read_text().splitlines()if l.startswith('**Main usefulness:**'))
 pending='[Packaged SQLite CLI](../eval/sqlite-cli-agent-20261019/analysis.md):fresh mmap body/global pilot pass;task API absent onthat image,so separate global pricing ispending.'
 addition='[Packaged SQLite CLI](../eval/sqlite-cli-agent-20261019/analysis.md):global scan '+gain+f',{keeps}/3 keeps;future {selected:,} selected/{native:,} native;lookup '+ratios+';task API absent.'
 current=current.replace(pending,addition)if pending in current else current if addition in current else current+' '+addition
 owned('experiments/wk-whole-kernel/STATUS.md','**Main usefulness:**',current)
 wk=next(l for l in(ROOT/'docs/implementation.md').read_text().splitlines()if l.startswith('| WK |')).split('|')
 wk[3]=' Sole whole-image census/P9 batch continues;named in-place headline,gained/lost andowners remain in STATUS. Main usefulness:global memory cap64 gains35.817%,kept5000 actual jobs;private helper process selection andbinding-only price remain open. Packaged SQLite: '+statement+' Six primary boots/33240 exact-output jobs;ordinary/API costs separate. Four runnable source targets;no new original name. Next:compose the required native-binding andtask-route substrate without weakening checks;keep onlyactive raw/builds after pushed analysis/CSV readback. '
 wk[4]=' [STATUS](../experiments/wk-whole-kernel/STATUS.md),[main results/five questions](../experiments/eval/usefulness-main/RESULTS.md),[packaged CLI analysis/CSVs](../experiments/eval/sqlite-cli-agent-20261019/analysis.md). '
 owned('docs/implementation.md','| WK |','|'.join(wk))
 poc=next(l for l in(ROOT/'docs/acceptance-pocs.md').read_text().splitlines()if l.startswith('| 8 |')).split('|')
 poc[5]=' Hook-free global memory loop remains the positive result:35.817% lower libsodium jobwall,48/48 wins,kept5000 actual jobs;128cap firstproposal rejected forpayback. Fresh packaged SQLite global trial:'+statement+' '
 poc[6]=' [Main results andcosts](../experiments/eval/usefulness-main/RESULTS.md),[CLI six-boot analysis/CSVs](../experiments/eval/sqlite-cli-agent-20261019/analysis.md). CLI fixed32pairs/5000future jobs;all3 copies retained. Native mapping backend remains;task route refuses absent API,so no private process orclosed compiled-allocator claim. Accounting/file/packaged minisign negatives andpipe typed-mutex refusal remain inmain results. Binding-only cost andisolated whole pause remain open. '
 owned('docs/acceptance-pocs.md','| 8 |','|'.join(poc))
 ordinary_paths={str(p.relative_to(ROOT))for p in HERE.rglob('*')if p.is_file()and '__pycache__'not in p.parts}
 ordinary_paths.update(subprocess.check_output(['git','ls-files','--',str(HERE.relative_to(ROOT))],cwd=ROOT,text=True).splitlines())
 ordinary_paths.update(str(p.relative_to(ROOT))for p in [main/'RESULTS.md',main/'results.csv',main/'research-questions.csv'])
 # The shared helper itself has already passed real local-Git controls.
 ordinary_paths.update(['experiments/wk-whole-kernel/owned_rows.py','experiments/wk-whole-kernel/test_owned_rows.py','experiments/wk-whole-kernel/publication.py'])
 # Isolate this multiline lesson addition as a standard three-way Git patch;
 # another lane may have added its own paragraphs meanwhile.
 lesson='docs/lessons/performance-attribution.md';base=subprocess.check_output(['git','show','HEAD:'+lesson],cwd=ROOT).decode()
 block="The same study's preparation-era contract still called indexed work a native\nsibling after the task route closed. The frozen primary plan always ran that\nwork as a separate serial global control. Its [scope correction](../../experiments/eval/sqlite-cli-agent-20261019/scope-correction.csv)\npreserves the old task contract andupdates only the current metadata;no\nexecution plan,timing orselection changes. Regenerate descriptive contracts\nfrom the actual frozen plan when a route changes,as well as input hashes.\n"
 patches={}
 if block not in base:
  anchor='retains the old label/count and0 additional KVM/compiler calls.\n';assert base.count(anchor)==1
  updated=base.replace(anchor,anchor+block)
  oldid=subprocess.check_output(['git','hash-object','--stdin'],cwd=ROOT,input=base.encode()).decode().strip();newid=subprocess.check_output(['git','hash-object','-w','--stdin'],cwd=ROOT,input=updated.encode()).decode().strip()
  patches[lesson]=('diff --git a/'+lesson+' b/'+lesson+'\nindex '+oldid+'..'+newid+' 100644\n'+''.join(difflib.unified_diff(base.splitlines(keepends=True),updated.splitlines(keepends=True),fromfile='a/'+lesson,tofile='b/'+lesson))).encode()
 lesson='docs/lessons/shared-checkout-commits.md';base=subprocess.check_output(['git','show','HEAD:'+lesson],cwd=ROOT).decode();marker='The [October19 packaged SQLite continuation]';start=base.index(marker);stop=base.index('\n\n',start)
 working=(ROOT/lesson).read_text();a=working.index(marker);b=working.index('\n\n',a);owned=working[a:b]
 updated=base[:start]+owned+base[stop:]
 if updated!=base:
  oldid=subprocess.check_output(['git','hash-object','--stdin'],cwd=ROOT,input=base.encode()).decode().strip();newid=subprocess.check_output(['git','hash-object','-w','--stdin'],cwd=ROOT,input=updated.encode()).decode().strip()
  patches[lesson]=('diff --git a/'+lesson+' b/'+lesson+'\nindex '+oldid+'..'+newid+' 100644\n'+''.join(difflib.unified_diff(base.splitlines(keepends=True),updated.splitlines(keepends=True),fromfile='a/'+lesson,tofile='b/'+lesson))).encode()
 note='WK applies the complete agent loop to an unchanged packaged SQLite CLI using real mmap bodies;'+statement+' Allthree copies/fullfuture workloads,ordinary cycle/API costs andboth refused task routes retained.0new targets/names. Minimal generic cached-index owned-line/hunk publisher avoids waiting for another lane andpreserves its staged/working paragraphs;six local-Git controls plus18 publication compatibility controls pass. OS-lifetime priority lock fixes observed normal-batch slot starvation;no KVM/compiler rerun. Explicit evidence pathspecs only.'
 commit=publish(ROOT,sorted(ordinary_paths),edits,note,pending_whole_files=('experiments/wk-whole-kernel/STATUS.md',),patch_edits=patches)
 state_path=ROOT/'.build/wk-whole-kernel/sqlite-cli-current.json';s=json.loads(state_path.read_text());s.update(phase='six primary KVM/packed replay andmain integration pushed;retirement pending',integrated_commit=commit);state_path.write_text(json.dumps(s));print(commit,flush=True)

if __name__=='__main__':main()
