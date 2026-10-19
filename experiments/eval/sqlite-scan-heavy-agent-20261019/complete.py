"""Publish the finished fixed cohort with owned shared rows, then retire its raw."""
from pathlib import Path
import csv,difflib,gzip,io,json,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'experiments/wk-whole-kernel')]
from runtime.measurement import table,table_rows
from publication import locked,submit_locked
from owned_rows import publish,replace_row
from retire_eval_raw import pushed_extracts,helpers
STATE=ROOT/'.build/wk-whole-kernel/sqlite-scan-heavy-agent-current.json'

def main():
 s=json.loads(STATE.read_text());assert s['rc']==0 and s['phase']=='available predeclared pairs complete; packed replay pending'
 raw,work=Path(s['raw']),Path(s['build']);subprocess.run([sys.executable,str(HERE/'summarize.py')],cwd=ROOT,check=True);subprocess.run([sys.executable,str(HERE/'replay.py')],cwd=ROOT,check=True)
 prices=table_rows(HERE,'main-intake');assert len(prices)==3-len(s.get('interrupted_primary',[])) and prices
 # Keep only actual derived reconstruction inputs, not duplicate guest trees.
 archive=raw/'derived-inputs.zip';members=[]
 candidates=[*sorted((work/'inputs').rglob('*')),*sorted((work/'source').rglob('*')),work/'agent',work/'legacy-agent',work/'configurable-default-agent',work/'legacy-agent.c',work/'restored-derived-image/bzImage']
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED)as z:
  for p in candidates:
   if p.is_file():name=str(p.relative_to(work));z.write(p,name);members.append(name)
 with zipfile.ZipFile(archive)as z:
  assert z.testzip()is None
  for name in members:assert z.read(name)==(work/name).read_bytes(),name
 table(HERE,'derived-input-readback',[dict(members=len(members),archive_bytes=archive.stat().st_size,exact_members_matched=len(members),canonical_assets_copied=0,new_compiler_calls=0,new_KVM_calls=0)])
 now=time.monotonic_ns();table(HERE,'whole-study-wall',[dict(started_monotonic_ns=s['started_monotonic_ns'],through_replay_monotonic_ns=now,whole_observed_wall_ns=now-s['started_monotonic_ns'],clock='CLOCK_MONOTONIC',scope='one whole current study including authoring, failed controls, all qualification/future jobs and packed replay; preceding inspection/historical construction unmeasured and unamortized; not sum of per-copy hypothetical charges or isolated switching pause')])
 gains=[float(r['native_gain_percent'])for r in prices];charges=[float(r['charged_seconds'])for r in prices];credits=[float(r['projected_credit_seconds'])for r in prices];keeps=sum(int(r['keep'])for r in prices);selected=sum(int(r['future_pairs'])for r in prices if r['keep']=='1');native=sum(int(r['future_pairs'])for r in prices if r['keep']=='0')
 statement=f'Scan-heavy SQLite: {len(prices)}/3 predeclared pairs complete ({len(s.get("interrupted_primary",[]))} interrupted, unpriced); matched native-policy benefit {min(gains):.3f}–{max(gains):.3f}%, {keeps}/{len(prices)} measured keeps, future pairs {selected} selected/{native} native; charge {min(charges):.3f}–{max(charges):.3f}s versus credit {min(credits):.3f}–{max(credits):.3f}s.'
 paragraph='<!-- WK SQLITE SCAN HEAVY -->\nThe [separate 32-scan/100-indexed-lookup SQLite population](../sqlite-scan-heavy-agent-20261019/analysis.md) reports the completed predeclared probe-free deployment pairs, retaining interruptions separately after real verification and process-group selection. **'+statement+'** All32 blocks,5%/24-win gates and10,000 future pairs/copy remain. The earlier eight-scan population andall its rejected decisions remain separate. This offers existing source-derived mmap graphs,not a new kernel source proposal,target orlinked name. Native,unchanged/eager uniform policies andreverse placement remain.\n\nApplication makespans,128-cycle mmap/read/munmap loops andcooperative API walls use CLOCK_MONOTONIC_RAW in separate scopes. The known prefix charges all current authoring,failed controls,counting andexport once before primary timing;whole study wall isreported separately. Prior inspection/historical construction remain excluded/unamortized;projected credit isnot measured net research profit. The counted pilot joins8 actual CLI descendants/800 mmap calls;the46-row native-default compatibility check passes after a retained missing-/tmp failure. The original8/100 default host text differs16bytes,so no byte-equivalence claim ismade. [Every price/cost](../sqlite-scan-heavy-agent-20261019/main-intake.csv),[ordinary loops](../sqlite-scan-heavy-agent-20261019/ordinary-contrasts.csv),[APIs](../sqlite-scan-heavy-agent-20261019/selection-costs.csv),[packed replay](../sqlite-scan-heavy-agent-20261019/packed-replay.csv). Private inner-helper selection,independent mutable algorithms andisolated binding/pause remain open.\n<!-- END WK SQLITE SCAN HEAVY -->\n'
 patches={}
 def patch(path,transform):
  relative=str(path.relative_to(ROOT));base=subprocess.check_output(['git','show','HEAD:'+relative],cwd=ROOT).decode();new=transform(base);path.write_text(transform(path.read_text()));patches[relative]=''.join(difflib.unified_diff(base.splitlines(True),new.splitlines(True),fromfile='a/'+relative,tofile='b/'+relative)).encode()
 def block(text):
  a='<!-- WK SQLITE SCAN HEAVY -->';b='<!-- END WK SQLITE SCAN HEAVY -->'
  if a in text:before,rest=text.split(a,1);_,after=rest.split(b,1);return before+paragraph+after
  return text.rstrip()+'\n\n'+paragraph
 patch(ROOT/'experiments/eval/usefulness-main/RESULTS.md',block)
 def result_rows(text):
  rows=list(csv.DictReader(io.StringIO(text)));fields=list(rows[0]);source='experiments/eval/sqlite-scan-heavy-agent-20261019/main-intake.csv';rows=[r for r in rows if r['source']!=source]
  for r in prices:rows.append(dict(component='__x64_sys_mmap',application='packaged SQLite 32scan/100lookup '+r['run'],proposal='existing eager scan/unchanged indexed mapping catalogue',gain_percent=r['native_gain_percent'],qualifying_wins=r['conservative_five_percent_wins'],matched_samples=32,decision='keep'if r['keep']=='1'else'rollback',future_jobs=r['future_CLI_jobs'],charged_seconds=r['charged_seconds'],projected_credit_seconds=r['projected_credit_seconds'],scope='separate scan-heavy population;native benefit uses within-compiled-guest uniform native median;all five separate native-only baselines percopy retained in separate-native-baselines.csv;fixed gates use faster paired native/unchanged/eager reference;cost includes whole current prefix;no new source target/name or net research-profit claim',source=source))
  out=io.StringIO();w=csv.DictWriter(out,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);return out.getvalue()
 patch(ROOT/'experiments/eval/usefulness-main/results.csv',result_rows)
 def questions(text):
  rows=list(csv.DictReader(io.StringIO(text)));fields=list(rows[0])
  for r in rows:
   if r['question']in ['agent evolution','usefulness without hooks']:r['answer']+='; '+statement;r['limit']+='; separate32scan population,existing catalogue,target/name count unchanged;whole prefix charged,prior inspection/historical construction unamortized'
  out=io.StringIO();w=csv.DictWriter(out,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);return out.getvalue()
 patch(ROOT/'experiments/eval/usefulness-main/research-questions.csv',questions)
 row='| WK | Codex (gpt-6.1-sol) | Sole P9 whole-image census and five research questions continue. Main bounded memory loop35.817%/keep5000. '+statement+' | [STATUS](../experiments/wk-whole-kernel/STATUS.md) preserves one named union,gains/losses/owners andcall-cost scopes. [New population/results](../experiments/eval/sqlite-scan-heavy-agent-20261019/analysis.md) retain all fixed samples,futures,failed controls andexact packed replay. Existing mmap graphs/native mapping backend;no new source target/name. Isolated binding/pause,private inner-helper selection,mutable algorithms andbroader PoC8 remain open. |'
 acceptance='| 8 | Matched cost and usefulness / agent evolution | WK | bounded global memory loop passed andleads usefulness; broader acceptance remains open | Global memory35.817%/48wins,kept5000;14.697s incremental charge/32.008s credit;61.844s cumulative round charge unrepaid. '+statement+' Fixed32blocks/5%/24wins/10000future pairs;interrupted copy unpriced,all negative trials retained. | [Main applications/costs](../experiments/eval/usefulness-main/RESULTS.md),[scan-heavy decisions/replay](../experiments/eval/sqlite-scan-heavy-agent-20261019/analysis.md). Matched native-policy gains andall separate-native sham baselines retained separately;application/ordinary/API timings use same clock,withseparate scopes. Existing mmap graphs/native mapping backend;0newtargets/names. Isolated binding/global pause,private inner-helper process selection,independent mutable algorithms andprofitable broad deployment remain open. |'
 rows={'docs/implementation.md':('| WK |',row),'docs/acceptance-pocs.md':('| 8 |',acceptance)}
 with locked(ROOT)as phase:
  p=HERE/'analysis.md';p.write_text(p.read_text().replace('# Packaged per-process SQLite: deployment decision pending','# Scan-heavy SQLite: '+str(len(prices))+' priced decisions; '+str(len(s.get("interrupted_primary",[])))+' interrupted')+'\nAll available predeclared primary pairs are complete; interrupted copies remain unpriced and are never repeated. [Packed replay](packed-replay.csv) regenerates the common tables from original packed guest exports using frozen readers,withzero compiler/KVM reruns. [Every native-only baseline](separate-native-baselines.csv) retains all five sham labels percompleted copy;these cross-boot differences aredescriptive,not matched causal gains oragent gates. [Each decision andcost scope](decision-cost-context.csv) reports ordinary unchanged/native loops,complete selection APIs,worst paired tails andall three decision gates separately fromapplication benefit. [Derived archive readback](derived-input-readback.csv) checks actual reconstruction inputs without canonical assets. [Whole current study wall](whole-study-wall.csv) remains separate fromper-copy fees/projected savings. No isolated switching pause,source-equivalence orall-eBPF closure claim ismade.\n')
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';lines=status.read_text().splitlines()
  for i,l in enumerate(lines):
   if l.startswith('**Latest application proposal:**'):lines[i]='**Latest application proposal:** [32scan/100lookup SQLite](../eval/sqlite-scan-heavy-agent-20261019/analysis.md): '+statement+' Existing graphs,0newtargets/names;ordinary/API scopes separate,isolated binding/pause open.'
  status.write_text('\n'.join(lines)+'\n');submit_locked(ROOT,phase,[p,status,*HERE.rglob('*.csv'),Path(__file__)],note=statement+' All fixed gates,ordinary/API costs,failed controls andpacked replay retained;0newsource targets/names.')
 paths=[str(p.relative_to(ROOT))for p in HERE.rglob('*')if p.is_file()and p.suffix in{'.py','.md','.json','.csv'}]
 for name in rows:(ROOT/name).write_bytes(replace_row((ROOT/name).read_bytes(),rows[name][0],rows[name][1]))
 commit=publish(ROOT,paths,rows,statement+' Completed available fixed copies andpacked-table replay; interrupted copies remain unpriced;all actual future choices retained. Native-default binary mismatch/failed boot kept;no new source target/name. Shared main/TODO edits use owned patches/row.',patch_edits=patches,coalesce_pending=True)
 checked=pushed_extracts(ROOT,HERE);records=[]
 for directory,kind in [(work,'finished scoped build;all analyses/key CSVs pushed;derived archive checked'),(raw,'finished scoped raw;all analyses/key CSVs pushed;packed replay checked')]:
  record=helpers.remove(directory,kind)
  if record:records.append(record)
 receipt=ROOT/'.build/wk-whole-kernel'/('retired-'+raw.name+'.json.gz');receipt.write_bytes(gzip.compress(json.dumps(dict(records=records,pushed_tables=sorted(checked),commit=commit)).encode(),mtime=0))
 with locked(ROOT)as phase:
  table(HERE,'retirement',records);table(HERE,'retirement-readback',[dict(exact_pushed_analyses_and_CSV_parts=len(checked),new_compiler_calls=0,new_KVM_calls=0,raw_replay_now_available=0)])
  p=HERE/'analysis.md';p.write_text(p.read_text()+'\nAfter exact origin/main readback ofall '+str(len(checked))+' analyses/key CSV parts,[retirement](retirement.csv) removes the finished build/raw. Earlier packed replay isnow historical;fresh raw replay isunavailable. Canonical assets,two full corpora andthe active census remain. Allocated path bytes arenot net storage reclamation.\n');submit_locked(ROOT,phase,[p,HERE/'retirement.csv',HERE/'retirement-readback.csv'],note='WK removed pushed completed scan-heavy SQLite build/raw:'+str(sum(r['allocated_regular_file_path_bytes']for r in records))+' allocated path bytes;all recursive analysis/CSV bytes checked,no active readers,canonical/two full corpora/active census retained.')
 # The derived economic table reads committed CSVs only; it needs no raw or
 # repeat guest and keeps missing/interrupted prices out of the denominator.
 command=[sys.executable,str(ROOT/'experiments/eval/usefulness-main/decision_payback.py'),'--pin',commit]
 subprocess.run(command,cwd=ROOT,check=True)
 s=json.loads(STATE.read_text());s.update(phase='pushed;finished scan-heavy study build/raw retired;receipt queued',rc=0);STATE.write_text(json.dumps(s));print(commit,flush=True)

if __name__=='__main__':main()
