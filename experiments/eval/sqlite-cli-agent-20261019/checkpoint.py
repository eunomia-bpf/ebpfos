"""Publish real source/route evidence without promoting pending application runs."""
from pathlib import Path
import gzip,hashlib,json,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measurement import report,table,table_rows
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from publication import locked,submit_locked

def main():
 s=json.loads((ROOT/'.build/wk-whole-kernel/sqlite-cli-current.json').read_text());r=Path(s['raw']);w=Path(s['build']);data=[];subprograms=[]
 for cohort,image in [('original','fdc2a01f8a48'),('original-aa8331','aa8331b8475b')]:
  row=json.loads(gzip.decompress((r/cohort/'verified.json.gz').read_bytes()))[0];v=row['verdict']
  data.append(dict(image=image,function=row['function'],compiled=int(row['ready']),own_admitted=int(v.get('global_root_verified',False)),complete_load=int(v.get('admitted',False)),stage=v['stage'],cause='dependency not compiled'if cohort=='original'else v['verification'],raw_failure_class=v['verification'],detail=v['verifier_message'],instructions=v['load_instructions'],global_functions=v['global_functions'],new_links=0))
  for p in v['subprogram_verdicts']:subprograms.append(dict(image=image,root=row['function'],**p))
 table(HERE,'source-qualification',data)
 if subprograms:table(HERE,'source-subprograms',subprograms)
 pilot=report(r/'global-pilot',HERE/'pilot-readback')
 known=int((w/'known-cost.ns').read_text())
 # Keep the first task-preparation table, then describe actual global inputs.
 # The counted global cohort freezes these exact bytes before its first job.
 if not(HERE/'task-inputs.csv').exists():(HERE/'task-inputs.csv').write_bytes((HERE/'inputs.csv').read_bytes())
 session=json.loads((HERE/'session.json').read_text());files=dict(session['files']);files['known-cost.ns']=str(w/'known-cost.ns')
 with zipfile.ZipFile(r/'measurement/consumed-inputs.zip')as archive:
  inputs=[]
  for name,path in files.items():
   data=Path(path).read_bytes();assert archive.read('build/'+name)==data,name
   inputs.append(dict(name=name,path=path,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),scope='actual frozen global primary cohort'))
 table(HERE,'inputs',inputs)
 table(HERE,'checkpoint',[dict(source_KVM_boots=2,task_native_pilot_boots=1,task_refused_pilot_boots=1,global_counted_pilot_boots=pilot['boots'],global_pilot_jobs=pilot['jobs'],primary_completed_boots=sum((p/'controller.rc.gz').exists()for p in (r/'measurement/kvm').glob('*')if p.is_dir()),known_measured_preparation_ns=known,pricing_result='pending',new_source_targets=0,new_linked_names=0)])
 (r/'reader-failures.json.gz').write_bytes(gzip.compress(json.dumps([dict(stage='global-pilot output readback',cause='reader used old task-peer assumption while global plan has no sibling',repair='re-read all15 existing outputs with explicit workload andactual peer receipt;no guest rerun',additional_KVM_calls=0),dict(stage='primary host cost intake',cause='gzip-only raw rows reader used onplain committed deployment CSV',repair='use common table_rows reader;primary guest had not launched',additional_KVM_calls=0)]).encode(),mtime=0))
 (HERE/'analysis.md').write_text(f'''# Packaged SQLite deployment: qualified global route, pricing pending

Raw: `{r.relative_to(ROOT)}/`. The fresh original mmap body **compiles and admits on aa8331** (25 load instructions,two real global functions),and both matched original/policy entry objects load in a real KVM global pilot. Its15 jobs pass exact packaged SQLite scan/indexed outputs andordinary-loop checks. Primary application pricing remains pending;no benefit,keep ornew name isclaimed. [Source verdicts](source-qualification.csv),[per-subprogram attribution](source-subprograms.csv),[actual checkpoint](checkpoint.csv),[pilot tables](pilot-readback/measurement-runs.csv).

The per-process route is **unaccepted**. The retained fdc2 credential image compiles the wrapper butlibbpf refuses unexported `ksys_mmap_pgoff` before verifier invocation. The census aa8331 image exports the checked packet mapping boundary andadmits the body,butits task pilot refuses absent `bpf_ebpfos_task_view_open` before any selected job. A native task pilot separately completesfive exact scan/native-lookup pairs. The two missing interfaces are neither policy verifier rejections norper-process compiled application execution. [Route refusals](route-refusals.csv). Historical e927 SQLite inputs have retired;these are new configured-source/image cohorts,not a causal rerun ofthe earlier study. No image iscopied ormodified.

The separately frozen [global plan](plan.json) uses unchanged Ubuntu `sqlite3`3.45.1-1ubuntu2.8 andits matching library. The67,268,608-byte generated database has16,384 rows with3,500-byte payloads. Each scan job opens/scans/closes eight connections insideone CLI process. Indexed controls query100 deterministic keys;ordinary controls perform128 one-page mmap/read/munmap cycles. Immutable read-only `unix-none` configuration andRAM-backed initramfs do not measure storage-device throughput,durability orconcurrent writers. Every query result andwhole stdout mustmatch;the database/input hashes are retained. [Application contract](application-contract.csv),[ordinary-loop contract](ordinary-call-contract.csv),[inputs](inputs.csv).

No primary timing preceded the global plan. It retains32 matched scan pairs (4rounds×8samples),reverse phase order onodd rounds,5%median gain,atleast24/32 qualifying wins,andprojected savings over5,000 actual future jobs exceeding known measured preparation plusguest qualification. Otherwise native isrestored before those5,000 jobs. Native Linux andunchanged compiled code are required references. Indexed lookups are a separate global negative control,not an unselected concurrent process. This is **global specialization for a scan workload**,not evidence for private per-process selection orshared-state compatibility. CLOCK_MONOTONIC measures complete job,ordinary loop andselection API in distinct scopes;binding-only cost andisolated switching pause remain unmeasured.

The already measured bounded-bit LLVM composer adds onlyMAP_POPULATE(0x8000) when protection/flags areexactly PROT_READ/MAP_SHARED;19 existing compiler controls pass. Original Linux mmap validation andnative mapping backend remain. Original/policy both receive ordinary O2/BPFv4. The scoped real native boundary isnot a placeholder body;all-eBPF closure andsource equivalence remain unproved. Source-qualification tools reuseRT0d3c5f9ab+NULL64391e131 with60dbe85f4 source/import localization. The borrowed current aa8331 image runs4CPUs/4096MiB withunchanged1M instruction budget,inherited2048-subprogram allowance versusupstream256. No verifier,kernel,KOperation orbudget change ismade.

Known pre-primary charge is{known/1e9:.6f}s fromactual source qualification,package intake,composer/client/database builds andallpilot VM/transport walls,including both refused routes. Untimed reasoning,archive intake andhistorical compiler/runtime/image construction remain excluded andunamortized;this is a lower bound. Other primary control/replica rounds willbe reported separately asstudy costs. The native pilot/global reader mistakenly expected a peer andthe cost reader attempted gzip onplain CSV;both retained host readback failures are repaired againstexisting data with0 new KVM calls. [Charged preparation](charged-preparation.csv).

The whole-image batch continues independently atits twice-daily cadence. This repeated mmap target adds0 source targets/linked names. Analysis/key CSVs mustbe pushed before finished owned raw/build retirement.
''')
 paths=[p for p in HERE.rglob('*')if p.is_file()and '__pycache__'not in p.parts]
 paths.append(ROOT/'docs/lessons/missing-fixture-prerequisite-not-verdict.md')
 with locked(ROOT)as phase:submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in paths],note='WK fresh mmap body admits onaa8331;retains fdc2 missing mapping export andaa task-API refusal asunexecuted task route,not verifier failures. Separate global pilot15jobs passes exact packaged SQLite/ordinary outputs;fixed32pair/5000future scan plan starts,primary result pending. Charges actual refused/control walls;0new source targets/names. Merges prerequisite lesson withreal evidence.')
 print('verified preflight queued',flush=True)

if __name__=='__main__':main()
