"""Finish the fixed cohort,check replay,publish final rows,andretire owned inputs."""
from pathlib import Path
import csv,gzip,hashlib,json,os,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table,table_rows
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from owned_rows import publish,replace_row
from publication import locked,submit_locked
from retire_eval_raw import pushed_extracts,helpers
from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location('deployment_publication',HERE/'publish.py');module=module_from_spec(spec);spec.loader.exec_module(module)
STATE=ROOT/'.build/wk-whole-kernel/sqlite-process-agent-current.json'
DERIVED=['attempts','decisions','functional','application-contrasts','ordinary','ordinary-contrasts','selection-api','selection-costs','future','loads','pairs','main-intake']
def snapshot():return{p.name:p.read_bytes()for stem in DERIVED for p in HERE.glob(stem+'*.csv')}
def main():
 s=json.loads(STATE.read_text());raw=Path(s['raw']);work=Path(s['build']);deadline=s['started_monotonic_ns']/1e9+6*3600
 while True:
  completed=[raw/(name+'-exit.json.gz')for name in ['priced-1','priced-2','priced-3']]
  for p in completed:
   if p.exists()and json.loads(gzip.decompress(p.read_bytes()))['rc']!=0:raise RuntimeError('retain failed priced pair;no automatic repeat:'+str(p))
  if all(p.exists()for p in completed):break
  if time.monotonic()>=deadline:raise RuntimeError('six-hour experiment wait expired;retain raw andrecord unaccepted')
  time.sleep(30)
 # The driver performs only its final reader/export now;wait for its completion
 # marker rather than racing that writer orrepeating any compile/KVM work.
 while json.loads(STATE.read_text())['phase']!='three primary pairs complete;publication/replay/retirement pending':
  if time.monotonic()>=deadline:raise RuntimeError('driver readback didnot finish inside six-hour experiment;retain raw')
  time.sleep(2)
 subprocess.run([sys.executable,str(HERE/'report.py')],cwd=ROOT,check=True);before=snapshot();subprocess.run([sys.executable,str(HERE/'report.py')],cwd=ROOT,check=True);after=snapshot();assert before==after,'primary CSV replay changed'
 table(HERE,'final-replay',[dict(primary_table_parts=len(before),exact_byte_matches=len(before),new_compiler_calls=0,new_KVM_calls=0,scope='same immutable raw KVM exports andcurrent reader;all three pairs;metadata/Git outside measured windows')])
 # Compress only derived reconstruction material. Canonical inputs andimage
 # bytes are not copied;load objects/intermediate units retire withthe build.
 archive=raw/'derived-reconstruction.zip';members=0
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for p in sorted(work.rglob('*')):
   if p.is_file()and not p.is_symlink()and'restored-derived-image'not in p.parts and p.suffix not in ['.o','.bc']:
    z.write(p,str(p.relative_to(work)));members+=1
 with zipfile.ZipFile(archive)as z:
  assert z.testzip()is None
  for name in z.namelist():assert z.read(name)==(work/name).read_bytes(),name
 table(HERE,'reconstruction-readback',[dict(members=members,bytes=archive.stat().st_size,canonical_IR_BTF_images_archived=0,load_objects_or_intermediate_units_archived=0,new_compiler_calls=0,new_KVM_calls=0)])
 rows=table_rows(HERE,'main-intake');assert len(rows)==3;gains=[float(r['native_gain_percent'])for r in rows];keeps=sum(r['keep']=='1'for r in rows);native=sum(int(r['future_pairs'])for r in rows if r['keep']=='0');selected=sum(int(r['future_pairs'])for r in rows if r['keep']=='1')
 with locked(ROOT):
  p=HERE/'analysis.md';p.write_text(p.read_text()+'\nThe complete three-pair cohort isfinished. [Final replay](final-replay.csv) reproduces every primary table part byte-for-byte fromthe original raw exports with0 compiler/KVM reruns. [Derived reconstruction readback](reconstruction-readback.csv) checks every compressed member;canonical IR/BTF/images andload objects/intermediate units areexcluded. Raw/build retirement waits for exact pushed recursive analysis/CSV readback.\n')
  edits={}
  def owned(path,prefix,row):
   p=ROOT/path;p.write_bytes(replace_row(p.read_bytes(),prefix,row));edits[path]=(prefix,row)
  path='docs/implementation.md';row=next(l for l in(ROOT/path).read_text().splitlines()if l.startswith('| WK |')).split('|')
  row[3]=f' Sole whole-image census/P9 continues;headline andgained/lost owners in STATUS. Main bounded global memory loop35.817%/keep5000. Packaged per-process deployment completes3/3 priced pairs:native gain{min(gains):.3f}–{max(gains):.3f}%,{keeps}keeps;actual future pairs {selected}selected/{native}native. Fixed wins/payback gates,costs andall tails retained. Ordinary/API prices share CLOCK_MONOTONIC_RAW;isolated binding/pause,private inner-helper selection andmutable algorithms remain open. Next:fix scoped allocator/pipe caller obligations andkeep the one image batch running. '
  row[4]=' [STATUS](../experiments/wk-whole-kernel/STATUS.md),[five questions/main result](../experiments/eval/usefulness-main/RESULTS.md),[completed deployment/CSVs](../experiments/eval/sqlite-process-agent-20261019/analysis.md). '
  owned(path,'| WK |','|'.join(row))
  path='docs/acceptance-pocs.md';row=next(l for l in(ROOT/path).read_text().splitlines()if l.startswith('| 8 |')).split('|')
  row[5]=f' Bounded global memory loop35.817%/48wins,kept5000;bootstrap unamortized. New packaged-process deployment completes verification/live selection/application measurement/decision/future work in3priced pairs:native gain{min(gains):.3f}–{max(gains):.3f}%,{keeps}keeps;future pairs {selected}selected/{native}native. Fixed32blocks/5%/24wins/10000future pairs;all cost gates andnegative controls retained. '
  row[6]=' [Main result/costs](../experiments/eval/usefulness-main/RESULTS.md),[complete deployment/replay](../experiments/eval/sqlite-process-agent-20261019/analysis.md). Existing real mmap graphs andnative mapping backend;0newnames. Application/ordinary/worker API scopes distinct;not isolated binding/global pause orindependent mutable algorithms. Broader acceptance remains open. '
  owned(path,'| 8 |','|'.join(row))
  paragraph='The [completed October19 deployment readback](../../experiments/eval/sqlite-process-agent-20261019/paginated-retirements.csv) repeats the flat-to-paginated export trap:the first full pair replaces pairs.csv andselection-api.csv,but their earlier queued hashes still name missing files. Submit their explicit retired pathspecs with the new<=1MB parts. Its [push recovery](../../experiments/eval/sqlite-process-agent-20261019/publication-recovery.csv) separately retains a remote temporary-pack unpack refusal;the existing durable committed receipt retries the same commit successfully. Neither repair reruns a guest orchanges measured data.'
  patch=module.patch_lesson('docs/lessons/shared-checkout-commits.md',paragraph);patches={'docs/lessons/shared-checkout-commits.md':patch}if patch else{}
 paths=[str(p.relative_to(ROOT))for p in HERE.rglob('*')if p.is_file()and'__pycache__'not in p.parts]
 mainroot=ROOT/'experiments/eval/usefulness-main';paths.extend(str((mainroot/n).relative_to(ROOT))for n in ['RESULTS.md','results.csv','research-questions.csv'])
 commit=publish(ROOT,paths,edits,f'WK completed3packaged-process deployment pairs:native gain{min(gains):.3f}–{max(gains):.3f}%,{keeps}keeps;future{selected}selected/{native}native pairs. All fixed rule/cost/negative controls,ordinary/API scopes,failed pilots andexact primary-table replay retained. No newtargets/names,compiler/KVM replay orkernel changes. Inactive pushed olderraw removed105811968allocated path bytes;current owned raw/build retire onlyafter this push.',pending_whole_files=('experiments/wk-whole-kernel/STATUS.md',),patch_edits=patches,coalesce_pending=True)
 checked=pushed_extracts(ROOT,HERE);records=[]
 for directory,kind in [(work,'finished rebuildable scoped build;image only restored retired derived input'),(raw,'finished scoped raw;all recursive analysis/CSV pushed;primary replay checked')]:
  record=helpers.remove(directory,kind)
  if record:records.append(record)
 with locked(ROOT)as phase:
  table(HERE,'retirement',records);table(HERE,'retirement-readback',[dict(pushed_recursive_analysis_CSVs=len(checked),primary_table_parts_replayed=len(before),raw_replay_now_available=0,new_compiler_calls=0,new_KVM_calls=0)])
  p=HERE/'analysis.md';p.write_text(p.read_text()+'\nAfter exact origin/main readback ofall '+str(len(checked))+' recursive analyses/key CSVs,[retirement](retirement.csv) removes the finished raw/build,largest first:'+str(sum(int(r['allocated_regular_file_path_bytes'])for r in records))+' allocated regular-file path bytes. Canonical inputs andtwo full census corpora stay;replay archives cited above are nowhistorical/deleted. Source,analyses,key extracts andthe exact historical replay result remain committed;a new raw replay isunavailable.\n')
  pstatus=ROOT/'experiments/wk-whole-kernel/STATUS.md';text=pstatus.read_text().replace('two active lane builds<3GB each','one active census build<3GB');pstatus.write_text(text)
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in [HERE/'retirement.csv',HERE/'retirement-readback.csv',p,pstatus]],note='WK removed finished pushed packaged-process deployment raw/build:'+str(sum(int(r['allocated_regular_file_path_bytes'])for r in records))+' allocated regular-file path bytes after exact recursive data push andprimary replay. Canonical inputs/two fullcensuses untouched;raw replay now unavailable.')
 s=json.loads(STATE.read_text());s.update(phase='three primary pairs/main result pushed;raw/build retired;cleanup record queued',integrated_commit=commit,raw_retired=True);STATE.write_text(json.dumps(s));print(commit,flush=True)
if __name__=='__main__':main()
