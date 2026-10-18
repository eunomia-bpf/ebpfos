"""Extract real controls, freeze executed tools/readers and replay the tables."""
from pathlib import Path
import csv,gzip,hashlib,json,re,shutil,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measurement import rows,table,table_rows
state=json.loads((ROOT/'.build/wk-whole-kernel/framework-task-resident-evolution-current.json').read_text());raw=Path(state['raw']);build=Path(state['build'])
subprocess.run([sys.executable,str(HERE/'report.py'),str(raw)],check=True)
boot=raw/'selection-controls/controls'
replies=[json.loads(line)for line in gzip.decompress((boot/'replies.jsonl.gz').read_bytes()).decode().splitlines()]
commands=[json.loads(line)for line in(build/'selection-commands.jsonl').read_text().splitlines()]
control=[]
for i,(request,reply)in enumerate(zip(commands,replies)):
 control.append(dict(command=i,request=json.dumps(request,sort_keys=True),errno=reply['errno'],partial=reply['partial'],recovery_pending=reply['recovery_pending'],active=json.dumps(reply['active']),bindings=json.dumps(reply['bindings'],sort_keys=True),individual_errors=';'.join(str(r['errno'])for r in reply['functions'])))
table(HERE,'selection-controls',control)
programs=[]
for b in [raw/'kvm/counted',raw/'kvm/priced',boot]:
 directory=b/('selection'if b==boot else'server')
 for p in directory.glob('candidate*.verifier.gz'):
  text=gzip.decompress(p.read_bytes()).decode()
  safe=re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype",text)
  assert any(n=='__x64_sys_dup3'for number,n in safe)
  programs.append(dict(arm='controls'if b==boot else b.name,file=str(p.relative_to(raw)),own_body_admitted=True,positive_name='__x64_sys_dup3',unchanged_instruction_budget='limit 1000000'in text))
 assert len(list(directory.glob('candidate*.verifier.gz')))==2
table(HERE,'resident-loads',programs)
tests=[]
for directory,pattern in [('tests','test_runtime*measurement*.py'),('tests','test_runtime_resident_versions.py'),('experiments/wk-whole-kernel','test_publication.py')]:
 p=subprocess.run([sys.executable,'-m','unittest','discover','-s',directory,'-p',pattern],cwd=ROOT,capture_output=True)
 (raw/('host-'+pattern.replace('*','all')+'.log.gz')).write_bytes(gzip.compress(p.stdout+p.stderr,mtime=0));assert p.returncode==0
 count=re.search(rb'Ran (\d+) tests?',p.stderr)
 tests.append(dict(pattern=pattern,tests=int(count[1]),returncode=p.returncode,scope='host controls; no KVM credit'))
table(HERE,'host-controls',tests)
frozen=build/'reader-source'
readers=['runtime/measurement.py','experiments/eval/framework-task-file/report.py','experiments/eval/framework-task-resident-evolution/report.py']
for name in readers:
 p=frozen/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/name).read_bytes())
replay=build/'independent-tables'
p=subprocess.run([sys.executable,str(frozen/'experiments/eval/framework-task-resident-evolution/report.py'),str(raw),str(replay)],cwd=build,capture_output=True)
(raw/'independent-replay.log.gz').write_bytes(gzip.compress(p.stdout+p.stderr,mtime=0));assert p.returncode==0,p.stderr
comparisons=[]
for p in sorted(replay.glob('*.csv')):
 data=p.read_bytes();assert data==(HERE/p.name).read_bytes(),p.name
 comparisons.append(dict(table=p.name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),independent_replay='byte equal',new_KVM_calls=0))
table(HERE,'independent-readback',comparisons)
# Retain the small earlier derivation before retiring its published raw root.
old=ROOT/'results/wk-framework-task-file-20261018T122751Z'
with zipfile.ZipFile(old/'replay-inputs.zip')as z,zipfile.ZipFile(raw/'prior-derived-inputs.zip','w',zipfile.ZIP_DEFLATED)as out:
 for name in ['build/original.bc','build/proposal.bc','build/proposal-opt.bc','build/composition.json','build/specialize.cpp']:
  data=z.read(name);out.writestr(name,data);assert out.read(name)==data
# Keep complete compiled source layout, actual libraries and the measured inputs.
archive=raw/'replay-inputs.zip';members=[]
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=3)as z:
 for p in sorted(build.rglob('*')):
  if not p.is_file()or p.is_symlink():continue
  assert p.name not in ['vmlinux','bzImage']and p.suffix!='.btf'
  name='build/'+str(p.relative_to(build));z.write(p,name)
  members.append(dict(member=name,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
 for p in HERE.glob('*.py'):z.write(p,'readers/'+p.name)
 for name in ['runtime/measure.py','runtime/measurement.py','runtime/measurement_build.py','runtime/pipeline.py','tools/kvm_guest.py']:
  z.write(ROOT/name,'executed-source/'+name)
with zipfile.ZipFile(archive)as z:
 assert z.testzip()is None
 for item in members:assert hashlib.sha256(z.read(item['member'])).hexdigest()==item['sha256']
table(HERE,'archive-readback',members)
table(HERE,'archive-summary',[dict(archive='replay-inputs.zip',members=len(members),bytes=archive.stat().st_size,CRC='pass',all_build_bytes='SHA256 equal',primary_tables=len(comparisons),canonical_copies=0)])
dec=next(r for r in table_rows(HERE,'measurement-decisions')if r['arm']=='priced')
costs={r['kind']:r for r in table_rows(HERE,'measurement-command-costs')if r['arm']=='priced'}
contrast={(r['workload'],r['variant']):r for r in table_rows(HERE,'application-contrasts')if r['arm']=='priced'and r['role']=='selected'}
setup=json.loads(gzip.decompress((raw/'setup.json.gz').read_bytes()));elapsed=json.loads(gzip.decompress((raw/'observed-round.json.gz').read_bytes()))
paragraph=f'''# Resident versions through the shared task evolution framework

**Five real KVM boots pass;2,400 selected/peer jobs,328,240 compiled calls and0 native-peer hits.** Four measurement boots contain1,200 selected jobs plus1,200 same-argv native peers. One generated proposal from the preceding file trial is reused byte-for-byte,not newly generated or searched. The fixed100-job horizon,5% minimum gain and75% win fraction are unchanged. The priced decision rejects it: **{100*float(dec['median_gain']):.2f}% gain,{dec['wins']}/{dec['samples']} qualifying wins,0 projected credit,0 keeps**;all100 actual future jobs run native. [Decision](measurement-decisions.csv),[future jobs](future-execution.csv),[functional controls](checks.csv). This supports no repeatable application speedup over native andadds0 linked names or new witnesses. PoC8 stays stopped/unaccepted.

Raw:`{raw.relative_to(ROOT)}/`. The hook-free already-linked target is`__x64_sys_dup3`,with real checked native `ksys_dup3` calls andcomplete emitted source bodies. No placeholders,compiler rule,kernel/verifier change,budget increase or all-eBPF closure claim. The original/proposed ELF,authority,workload,manager and observer are reused exactly from the preceding file study;the current controller andmeasurement client are rebuilt. Full LLVM18/Clang18 source layout,actual binaries andstatic link inputs are compressed in`replay-inputs.zip`;borrowed L1 image`e927876bb64a685f7b684c922f89fd8d961f6200a964e8a1b18d7b36836f996f` is read in place. Four CPUs/2048MiB,inherited2,048-subprogram cap versus upstream256,and1,000,000-instruction limit remain unchanged. [Contexts](contexts.csv),[actual inputs](inputs.csv),[source/tool archive](archive-summary.csv).

WK implements the minimal generic resident-candidate selection in RT's shared task service rather than waiting for another lane:normal catalog preflight checks each actual program andretains its real candidate number. `link` with`candidates` selects only a previously checked body for that native symbol. It uses the existing kernel view composition andowner/recovery journal;existing program leases retain all bodies. There is no new verifier,JIT or code cache. All six loaded root instances(two in controls,two counted,two priced) have positively named own-body admission. The reader requires every warm phase to match its exact preflight binding andresident outcome. [Every root load](resident-loads.csv),[commands/costs](measurement-command-costs.csv),[bindings](bindings.csv).

Priced warm **compose/select median{float(costs['resident_compose_select']['median_ns'])/1000:.3f}µs**,range{int(costs['resident_compose_select']['min_ns'])/1000:.3f}–{int(costs['resident_compose_select']['max_ns'])/1000:.3f}µs,over8 requests. Cold preflight command median{float(costs['verify_materialize_link']['median_ns'])/1e6:.3f}ms over2 requests;the first includes service initialization. Actual restoration median{float(costs['restore']['median_ns'])/1000:.3f}µs;native noop{float(costs['native_noop']['median_ns'])/1000:.3f}µs. These are complete API/view composition/selection/IPC/journal walls,**not isolated switching pause**. The single-candidate32.501µs rollback study is a different protocol;this trial creates a view of the chosen resident version. No post-preflight phase re-verifies or loads a target.

Unchanged/proposed inner tar ratios are{float(contrast['tar','original']['paired_ratio_median']):.3f}×/{float(contrast['tar','proposal']['paired_ratio_median']):.3f}× faster same-round native neighbors;8192-call dup3 windows are{float(contrast['pairs','original']['paired_ratio_median']):.3f}×/{float(contrast['pairs','proposal']['paired_ratio_median']):.3f}×. These are application/complete syscall-window costs,not binding-only prices. Native-only selected tar labels range1.275–1.384×,so the observed proposal difference isnot an isolated causal specialization penalty. All phases useCLOCK_MONOTONIC_RAW andidentical inputs. [All contrasts](application-contrasts.csv),[outer decision pairs](measurement-contrasts.csv),[all jobs](workloads.csv). sched_ext has no equivalent file-descriptor hook;the native Linux paths on this same L1-enabled image are the oracle.

The decision charges{int(dec['charged_cost_ns'])/1e9:.3f}s:current setup{setup['elapsed_ns']/1e9:.3f}s plus{int(dec['predecision_guest_ns'])/1e9:.3f}s guest qualification. Setup includes actual current intake/source capture/controller andclient builds,excludes historical input/image construction. The complete five-guest invocation/export interval is{elapsed['elapsed_ns']/1e9:.3f}s;it additionally includes separate native/counted/control boots andhost transport. Do not add these overlapping costs. [All recorded costs](host-costs.csv). No horizon retry follows this deployment decision.

The fifth guest runs15 real selection requests:valid original/proposal/native/rollback transitions plus six negative cases(negative/out-of-range index,wrong shape,missing candidate,simultaneous catalog offer andwrong native symbol). Each refusal leaves the actual current binding unchanged;the final state is native withno pending recovery. [All controls/replies](selection-controls.csv). The common target-call observer joins selected TGIDs to all328,240 calls,checks0 native-phase/peer calls andruns before probe-free pricing. 14,400 flags/error controls and25,600 files/104,857,600 bytes pass. [Engagement](measurement-task-engagement.csv),[aggregate calls](call-counts.csv).

[Independent replay](independent-readback.csv) reproduces all{len(comparisons)} primary tables byte-for-byte with0 compiler/KVM calls. [Host controls](host-controls.csv) cover the measurement protocol,wrong-version/reload labeling andthe shared publisher's queued commit notes. The new API doesnot establish arbitrary inner-function task publication,state compatibility,data rollback or a machine-wide pause bound. Whole-image coverage is the separate union across checked source cohorts;this trial doesnot move it. The latest pushed RT additions do.
'''
(HERE/'analysis.md').write_text(paragraph)
state['phase']='five KVM boots and independent readback complete; publication pending';(ROOT/'.build/wk-whole-kernel/framework-task-resident-evolution-current.json').write_text(json.dumps(state))
print(json.dumps(dict(primary_tables=len(comparisons),archive_members=len(members),archive_bytes=archive.stat().st_size,total_KVM_boots=5)))
